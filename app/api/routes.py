from collections.abc import Iterator
from datetime import datetime
from datetime import timedelta
from datetime import timezone
import logging
import os
import re
from typing import Literal
from typing import TypedDict

from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Path
from fastapi import Query
from fastapi import Request
from fastapi import Response
from fastapi.responses import JSONResponse
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from pydantic import Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.abuse.persistence import flagged
from app.abuse.persistence import LinkBlockedError
from app.abuse.persistence import LinkWarningError
from app.abuse.persistence import review
from app.abuse.schemas import ReviewRequest
from app.api.auth import require_analytics
from app.api.auth import require_edit
from app.api.auth import require_keys
from app.api.auth import require_platform_admin
from app.api.auth import require_read
from app.api.auth import require_write
from app.api.principal import Principal
from app.cache.redis_client import read_cache
from app.cache.redis_client import redis_client
from app.core.config import settings
from app.db.database import get_db
from app.models.api_key import APIKey
from app.models.identity import ANONYMOUS_WORKSPACE_ID
from app.models.url import URL
from app.models.url_verdict import URLVerdict
from app.observability.metrics import record_redirect
from app.repositories.url_repository import AliasTakenError
from app.schemas.url_schema import BulkRequest
from app.schemas.url_schema import normalize_tag
from app.schemas.url_schema import URLCreate
from app.schemas.url_schema import URLPatch
from app.schemas.url_schema import URLResponse
from app.services import anonymous
from app.services.activity_signals import signals
from app.services.analytics_service import AnalyticsService
from app.services.analytics_service import URLNotFoundError
from app.services.api_keys import create_key
from app.services.api_keys import KeyScopeError
from app.services.api_keys import list_keys
from app.services.api_keys import revoke_key
from app.services.bulk_links import run_bulk
from app.services.feature_flags import admin_view
from app.services.feature_flags import FlagChange
from app.services.feature_flags import set_flag
from app.services.link_attribution import Attribution
from app.services.link_attribution import creation_attribution
from app.services.url_service import LinkExpiredError
from app.services.url_service import LinkPasswordRequired
from app.services.url_service import URLService
from app.services.usage import require_usage_admin
from app.services.usage import usage_snapshot

logger = logging.getLogger(__name__)
router = APIRouter()
service = URLService()
analytics_service = AnalyticsService()


class PasswordOptions(TypedDict, total=False):
    password: str


@router.post(
    "/shorten",
    response_model=URLResponse,
    summary="Shorten a public HTTP(S) URL",
    responses={
        409: {"description": "Alias already allocated"},
        422: {"description": "Invalid URL, alias, or expiry"},
    },
)
def create_short_url(
    req: URLCreate,
    request: Request,
    key: Principal = Depends(require_write),
    db: Session = Depends(get_db),
):
    from app.services.trust import consume_creation
    from app.services.trust import creation_user
    from app.services.trust import destination_denied

    attribution = creation_attribution(key, request.headers)
    owner = creation_user(db, key)
    if destination_denied(db, str(req.long_url)):
        raise HTTPException(
            422,
            detail={
                "code": "destination_denied",
                "message": "This destination is not allowed",
            },
        )
    consume_creation(db, owner, key.workspace_id)
    try:
        code = service.shorten(
            db,
            str(req.long_url),
            req.custom_alias,
            req.expires_at,
            created_by=str(key.id),
            workspace_id=key.workspace_id,
            created_by_user_id=owner.id,
            attribution=attribution,
            **(
                PasswordOptions(password=req.password)
                if req.password is not None
                else PasswordOptions()
            ),
        )
    except AliasTakenError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {"short_code": code, **attribution.fields()}


@router.post("/shorten/anonymous", response_model=None)
def anonymous_create(payload: anonymous.Input, db: Session = Depends(get_db)):
    try:
        url, features = anonymous.screen(db, payload)
        expiry = datetime.now(timezone.utc) + timedelta(days=7)
        code = service.shorten(
            db,
            url,
            expires_at=expiry,
            workspace_id=ANONYMOUS_WORKSPACE_ID,
            attribution=Attribution("anonymous"),
            anonymous_screen=features,
        )
    except HTTPException:
        raise
    except Exception:
        db.rollback()
        raise anonymous.refuse(
            "error", 503, "Temporarily unavailable", 30
        ) from None
    anonymous.counter.labels("created").inc()
    if features.score >= settings.ABUSE_GRAY_LOW:
        anonymous.counter.labels("flagged").inc()
    return {
        "short_code": code,
        "short_url": f"{settings.PUBLIC_WEB_URL}/s/{code}",
        "expires_at": expiry,
    }


@router.post(
    "/urls/bulk/validate",
    summary="Preview bulk rows without consuming quota",
    response_model=None,
)
def bulk_validate(
    req: BulkRequest,
    request: Request,
    key: Principal = Depends(require_write),
    db: Session = Depends(get_db),
):
    return run_bulk(db, key, req.rows, headers=request.headers)


@router.post(
    "/urls/bulk",
    summary="Create all rows in one transaction",
    response_model=None,
)
def bulk_create(
    req: BulkRequest,
    request: Request,
    key: Principal = Depends(require_write),
    db: Session = Depends(get_db),
):
    return run_bulk(db, key, req.rows, commit=True, headers=request.headers)


@router.get("/analytics/{short_code}", response_model=None)
def analytics(
    short_code: str,
    key: Principal = Depends(require_analytics),
    db: Session = Depends(get_db),
):
    try:
        return analytics_service.get_analytics(
            db, short_code, workspace_id=key.workspace_id
        )
    except URLNotFoundError as exc:
        raise HTTPException(
            status_code=404, detail="Analytics not found"
        ) from exc
    except Exception as exc:
        logger.exception("Failed to load analytics")
        raise HTTPException(
            status_code=503, detail="Analytics unavailable"
        ) from exc


@router.get(
    "/urls",
    summary="List recent links, excluding soft-deleted entries",
    response_model=None,
)
def list_urls(
    limit: int = Query(default=20, ge=1, le=100),
    q: str | None = Query(default=None, max_length=100),
    tag: str | None = Query(default=None),
    status: Literal["active", "archived", "all"] = Query(default="active"),
    offset: int = Query(default=0, ge=0),
    created_via: Literal["human", "api", "agent", "unknown"] | None = Query(
        default=None
    ),
    key: Principal = Depends(require_read),
    db: Session = Depends(get_db),
):
    if tag is not None:
        try:
            tag = normalize_tag(tag)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
    try:
        return service.list_recent_urls(
            db,
            limit=limit,
            workspace_id=key.workspace_id,
            q=q,
            tag=tag,
            status=status,
            offset=offset,
            created_via=created_via,
        )
    except Exception as exc:
        logger.exception("Failed to list URLs")
        raise HTTPException(
            status_code=503, detail="URL listing unavailable"
        ) from exc


def get_health_db() -> Iterator[Session | None]:
    """Allow readiness to report session acquisition failures as degraded."""
    sessions = get_db()
    try:
        db = next(sessions)
    except Exception:
        logger.exception("Database session unavailable for health check")
        db = None
    try:
        yield db
    finally:
        sessions.close()


@router.get("/health", response_model=None)
def health(request: Request, db: Session | None = Depends(get_health_db)):
    db_status = "reachable"

    try:
        if db is None:
            raise RuntimeError("Database session unavailable")
        db.execute(text("SELECT 1"))
    except Exception:
        logger.exception("Database health check failed")
        db_status = "unreachable"

    try:
        redis_ok = bool(read_cache(redis_client.ping))
        redis_status = "reachable" if redis_ok else "unreachable"
    except Exception:
        redis_status = "unreachable"

    overall_status = (
        "ok"
        if db_status == "reachable" and redis_status == "reachable"
        else "degraded"
    )

    body: dict[str, object] = {
        "status": overall_status,
        "db": db_status,
        "redis": redis_status,
    }

    supervisor = getattr(request.app.state, "supervisor", None)
    if settings.APP_ROLE in {"all", "worker"}:
        workers = supervisor.snapshot() if supervisor else {}
        body["workers"] = workers
        body["migrations"] = (
            "ready" if supervisor and supervisor.ready.is_set() else "pending"
        )
        if (
            not workers
            or body["migrations"] != "ready"
            or not all(w["healthy"] for w in workers.values())
        ):
            body["status"] = overall_status = "degraded"
    if overall_status != "ok":
        return JSONResponse(status_code=503, content=body)
    return body


@router.get("/admin/usage")
def admin_usage(
    principal=Depends(require_usage_admin), db: Session = Depends(get_db)
):
    return JSONResponse(
        usage_snapshot(db), headers={"Cache-Control": "no-store"}
    )


@router.get("/status")
def reliability_status():
    from app.services.reliability import public_controls

    return JSONResponse(
        public_controls(), headers={"Cache-Control": "no-store"}
    )


@router.get("/livez", response_model=None)
def livez(response: Response):
    """Process liveness; deliberately independent of backing services."""
    revision = os.getenv("RENDER_GIT_COMMIT", "")
    if re.fullmatch(r"[0-9a-f]{40}", revision):
        response.headers["X-Deployment-Revision"] = revision
    return {"status": "ok"}


@router.get("/health/redis", response_model=None)
def redis_health():
    try:
        pong = read_cache(redis_client.ping)
        size = read_cache(redis_client.dbsize)
        if pong is None or size is None:
            raise RuntimeError("Redis read failed")
        return {
            "status": "ok" if pong else "error",
            "redis": "reachable" if pong else "unreachable",
            "dbsize": size,
        }
    except Exception:
        logger.exception("Redis health check failed")
        raise HTTPException(status_code=503, detail="Redis unavailable")


@router.get(
    "/urls/{code}",
    summary="Read a link in the current workspace",
    response_model=None,
)
def get_url(
    code: str,
    key: Principal = Depends(require_read),
    db: Session = Depends(get_db),
):
    rows = service.repo.list_recent(
        db, limit=1, workspace_id=key.workspace_id, status="all", code=code
    )
    if not rows:
        raise HTTPException(404, "Not found")
    return rows[0]


@router.patch(
    "/urls/{code}",
    summary="Edit metadata, expiry or paused state",
    response_model=None,
)
def update_url(
    code: str,
    patch: URLPatch,
    key: Principal = Depends(require_edit),
    db: Session = Depends(get_db),
):
    if not service.update(db, code, patch, key):
        raise HTTPException(404, "Not found")
    return get_url(code, key, db)


@router.delete(
    "/urls/{code}",
    status_code=204,
    summary="Soft-delete a link and evict its cache",
    responses={404: {"description": "Missing or already deleted"}},
)
def delete_url(
    code: str,
    key: Principal = Depends(require_edit),
    db: Session = Depends(get_db),
):
    if not service.delete(
        db,
        code,
        workspace_id=key.workspace_id,
        user_id=key.user_id if not key.allows("links:manage") else None,
        api_key_id=(
            key.api_key_id
            if not key.allows("links:manage") and key.user_id is None
            else None
        ),
    ):
        raise HTTPException(status_code=404, detail="Not found")
    return Response(status_code=204)


class KeyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100, pattern=r".*\S.*")
    scopes: list[Literal["read", "write", "admin"]] = Field(
        min_length=1, max_length=3
    )


@router.post("/api-keys", status_code=201, response_model=None)
def new_key(
    payload: KeyCreate,
    key: Principal = Depends(require_keys),
    db: Session = Depends(get_db),
):
    creator = key.user_id
    if key.api_key_id is not None:
        parent = db.get(APIKey, key.api_key_id)
        creator = parent.created_by_user_id if parent is not None else None
    try:
        row, raw = create_key(
            db,
            payload.name,
            list(payload.scopes),
            workspace_id=key.workspace_id,
            created_by_user_id=creator,
        )
    except KeyScopeError:
        db.rollback()
        raise HTTPException(
            403, "Key scopes exceed creator membership"
        ) from None
    return {
        "id": row.id,
        "name": row.name,
        "prefix": row.prefix,
        "scopes": row.scopes,
        "key": raw,
    }


@router.get("/api-keys", response_model=None)
@router.get(
    "/admin/keys",
    summary="List key metadata (never key hashes)",
    response_model=None,
)
def admin_keys(
    key: Principal = Depends(require_keys),
    db: Session = Depends(get_db),
):
    return list_keys(db, workspace_id=key.workspace_id)


@router.delete("/api-keys/{key_id}", status_code=204)
@router.delete("/admin/keys/{key_id}", status_code=204)
def admin_revoke(
    key_id: int,
    key: Principal = Depends(require_keys),
    db: Session = Depends(get_db),
):
    if not revoke_key(
        db, key_id, workspace_id=key.workspace_id, actor_id=key.user_id
    ):
        raise HTTPException(404, "Key not found")
    return Response(status_code=204)


@router.get(
    "/admin/flagged",
    summary="Unreviewed suspicious and malicious links",
    response_model=None,
)
def admin_flagged(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    key: Principal = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    return flagged(db, limit, offset, workspace_id=None)


@router.post("/admin/flagged/{code}/review", status_code=204)
def admin_review(
    code: str,
    request: ReviewRequest,
    key: Principal = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    url = db.query(URL).filter_by(short_code=code).first()
    if url is None or not review(
        db, code, request.decision, str(key.id), workspace_id=url.workspace_id
    ):
        raise HTTPException(404, "Verdict not found")
    return Response(status_code=204)


@router.get(
    "/urls/{code}/status",
    summary="Link lifecycle without redirecting or recording a click",
    response_model=None,
)
def url_status(
    code: str = Path(pattern=r"^[A-Za-z0-9_-]{1,32}$"),
    key: Principal = Depends(require_read),
    db: Session = Depends(get_db),
):
    row = (
        db.query(URL)
        .filter_by(short_code=code, workspace_id=key.workspace_id)
        .first()
    )
    if row is None:
        raise HTTPException(404, "Not found")
    verdict = (
        db.query(URLVerdict)
        .filter_by(short_code=code, workspace_id=key.workspace_id)
        .first()
    )
    state = "active"
    if row.deleted_at is not None:
        state = "deleted"
    elif row.archived_at is not None:
        state = "archived"
    elif row.expires_at and row.expires_at.replace(
        tzinfo=timezone.utc
    ) <= datetime.now(timezone.utc):
        state = "expired"
    elif verdict and (
        verdict.review_decision == "block"
        or (
            verdict.verdict == "malicious"
            and verdict.review_decision != "allow"
        )
    ):
        state = "blocked"
    return {
        "short_code": code,
        "status": state,
        "expires_at": row.expires_at,
        "verdict": verdict.verdict if verdict else "pending",
    }


@router.get(
    "/admin/activity/{code}",
    summary="Per-code clicks and actual 429s in completed minute buckets",
    response_model=None,
)
def activity(
    code: str = Path(pattern=r"^[A-Za-z0-9_-]{1,32}$"),
    window_minutes: int = Query(60, ge=1, le=60),
    key: Principal = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    # Explicit global lookup only after the platform-admin dependency succeeds.
    url = db.query(URL).filter_by(short_code=code).first()
    if url is None or url.workspace_id == ANONYMOUS_WORKSPACE_ID:
        raise HTTPException(404, "Not found")
    return signals(db, code, window_minutes, workspace_id=url.workspace_id)


@router.get(
    "/{code}",
    status_code=307,
    response_class=RedirectResponse,
    responses={
        307: {"description": "Redirect to active destination"},
        404: {"description": "Missing or deleted link"},
        410: {"description": "Expired link"},
        451: {"description": "Blocked by abuse verdict or admin review"},
    },
)
def redirect(code: str, db: Session = Depends(get_db)):
    try:
        long_url = service.resolve(db, code)
    except LinkPasswordRequired:
        return RedirectResponse(
            url=settings.PUBLIC_WEB_URL + "/unlock/" + code,
            headers={"Cache-Control": "no-store"},
        )
    except LinkWarningError:
        return RedirectResponse(url=settings.PUBLIC_WEB_URL + "/warn/" + code)
    except LinkBlockedError as exc:
        raise HTTPException(status_code=451, detail=str(exc)) from exc
    except LinkExpiredError as exc:
        raise HTTPException(status_code=410, detail=str(exc)) from exc

    if not long_url:
        raise HTTPException(status_code=404, detail="Not found")

    record_redirect()
    return RedirectResponse(url=long_url)


@router.get("/admin/flags", response_model=None)
def get_flags(
    response: Response,
    principal: Principal = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    try:
        return admin_view(db)
    except Exception:
        db.rollback()
        raise HTTPException(
            503,
            "Feature controls unavailable",
            headers={"Cache-Control": "no-store", "Retry-After": "5"},
        ) from None


@router.patch("/admin/flags/{name}", response_model=None)
def patch_flag(
    name: str,
    change: FlagChange,
    response: Response,
    principal: Principal = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    try:
        changed = set_flag(db, name, change, str(principal.user_id))
        return {"changed": changed, **admin_view(db)}
    except HTTPException:
        raise
    except Exception:
        db.rollback()
        raise HTTPException(
            503,
            "Feature controls unavailable",
            headers={"Cache-Control": "no-store", "Retry-After": "5"},
        ) from None


@router.get("/bio/{handle}")
def public_bio(
    handle: str,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    import time

    from fastapi import BackgroundTasks

    from app.api.trust import public_limit
    from app.cache import redis_client as cache
    from app.services.bio_pages import count_view
    from app.services.bio_pages import public_view

    public_limit(request)
    try:
        pipe = cache.redis_client.pipeline(transaction=True)
        key = f"bio:cap:{int(time.time()) // 60}"
        pipe.incr(key)
        pipe.expire(key, 120)
        count = pipe.execute()[0]
    except Exception:
        count = 0
    if count > 120:
        raise HTTPException(
            429, "Rate limit exceeded", headers={"Retry-After": "60"}
        )
    try:
        page_id, data = public_view(db, handle)
    except HTTPException:
        return JSONResponse(
            {"detail": "Page not found"},
            status_code=404,
            headers={"Cache-Control": "no-store", "X-Robots-Tag": "noindex"},
        )
    except Exception:
        db.rollback()
        return JSONResponse(
            {"detail": "Bio unavailable"},
            status_code=503,
            headers={"Cache-Control": "no-store", "X-Robots-Tag": "noindex"},
        )
    tasks = BackgroundTasks()
    tasks.add_task(count_view, page_id)
    return JSONResponse(
        data,
        background=tasks,
        headers={"Cache-Control": "no-store", "X-Robots-Tag": "noindex"},
    )

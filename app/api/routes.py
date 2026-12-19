"""Serve link management, public navigation and operational probes.

Workspace dependencies scope private resources. Global moderation requires a
separate grant. The link service owns reservation, persistence and redirect
resolution.
"""

from collections.abc import Iterator
from datetime import datetime
from datetime import timedelta
from datetime import timezone
import logging
import os
import re
from typing import cast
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
    """Distinguish omitted protection from a supplied password.

    Attributes:
        password: Plain text forwarded only when protection was requested.
    """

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
) -> dict[str, str | None]:
    """Create a short link with an optional alias, password or expiry.

    \f

    Args:
        req: Validated destination and link options.
        request: Headers used to record client attribution.
        key: Writer whose verified human owner pays the creation allowance.
        db: Session for destination checks, quota, reservation and outbox.

    Returns:
        Reserved code and origin metadata after the service commits. Repeating
        a generated-code request can create a second link.

    Raises:
        HTTPException: Owner or quota checks failed, the destination was
            denied, or an alias collision returned 409.
    """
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
def anonymous_create(
    payload: anonymous.Input, db: Session = Depends(get_db)
) -> dict[str, str | datetime]:
    """Create a temporary short link that expires in seven days.

    \f

    Args:
        payload: Public destination and challenge response.
        db: Session for screening and insertion in the anonymous workspace.

    Returns:
        Code, public short URL and UTC deadline. Successful attempts update
        creation and, when applicable, flagged counters.

    Raises:
        HTTPException: Screening or limits refused creation, or an unexpected
            error triggered rollback and a retryable 503.
    """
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
        # Keep failed screening closed and count the redacted refusal.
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
) -> dict[str, object]:
    """Preview row errors and available capacity without creating links.

    \f

    Args:
        req: Candidate rows in submission order.
        request: Provides headers for origin classification.
        key: Workspace writer whose owner and allowances are checked.
        db: Read session for quota and alias checks. No capacity is reserved.

    Returns:
        Current allowance and per-row results. A successful preview cannot
        guarantee that a later submission will fit.

    Raises:
        HTTPException: Import controls, size or caller eligibility prevent
            preview.
    """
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
) -> dict[str, list[dict[str, str | int | None]]]:
    """Create a batch of links together. Invalid rows prevent the entire
    import.

    \f

    Args:
        req: Ordered rows to validate again at submission.
        request: Origin headers shared by all created links.
        key: Writer supplying workspace and verified creator context.
        db: Commits quotas, links, tags, abuse work and the audit together.

    Returns:
        Numbered codes and attribution. Counts and cache eviction follow
        commit. A retry can allocate additional codes.

    Raises:
        HTTPException: Policy or quota refusal, invalid rows, an alias race or
            an unavailable write path.
    """
    # commit=True returns only created rows on success.
    return cast(
        dict[str, list[dict[str, str | int | None]]],
        run_bulk(db, key, req.rows, commit=True, headers=request.headers),
    )


@router.get("/analytics/{short_code}", response_model=None)
def analytics(
    short_code: str,
    key: Principal = Depends(require_analytics),
    db: Session = Depends(get_db),
) -> dict[str, str | int | list[datetime | str | None]]:
    """Read the click count and recorded timestamps for a link.

    \f

    Args:
        short_code: Code to look up without navigating to the destination.
        key: Analytics reader selecting the tenant.
        db: Session for the scoped lookup and click queries.

    Returns:
        Link code, count and timestamps from stored click history.

    Raises:
        HTTPException: 404 for a missing or inaccessible link, 503 for a read
            failure.
    """
    try:
        return analytics_service.get_analytics(
            db, short_code, workspace_id=key.workspace_id
        )
    except URLNotFoundError as exc:
        raise HTTPException(
            status_code=404, detail="Analytics not found"
        ) from exc
    except Exception as exc:
        # Keep the analytics 503 contract on unexpected read failures.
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
) -> list[dict[str, str | int | bool | list[str] | None]]:
    """Browse recent links with click counts and tags. Deleted links are
    omitted.

    \f

    Args:
        limit: Page size from 1 to 100.
        q: Literal substring of the code, title or destination.
        tag: Label normalized before exact matching.
        status: Archive filter, independent of the expiry deadline.
        offset: Matching rows to skip.
        created_via: Optional origin filter. Unknown matches absent
            attribution.
        key: Reader establishing the workspace for all filters.
        db: Session for the link aggregate and tag lookup.

    Returns:
        Newest matches first, including rows with no clicks.

    Raises:
        HTTPException: 422 for invalid tag syntax or 503 if listing fails.
    """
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
        # Keep listing failures distinct from an empty workspace.
        logger.exception("Failed to list URLs")
        raise HTTPException(
            status_code=503, detail="URL listing unavailable"
        ) from exc


def get_health_db() -> Iterator[Session | None]:
    """Let readiness report a missing database session as degraded.

    Yields:
        A request session or None on acquisition failure. The dependency
        generator is closed in either case.
    """
    sessions = get_db()
    try:
        db = next(sessions)
    except Exception:
        # Report degraded health even if session acquisition fails.
        logger.exception("Database session unavailable for health check")
        db = None
    try:
        yield db
    finally:
        sessions.close()


@router.get("/health", response_model=None)
def health(
    request: Request, db: Session | None = Depends(get_health_db)
) -> dict[str, object] | JSONResponse:
    """Check database and Redis availability and report worker readiness where
    applicable.

    \f

    Args:
        request: Application state holding the optional worker supervisor.
        db: Probe session, possibly absent after acquisition failure.

    Returns:
        Reachability details after a SQL probe and a breaker-aware Redis ping.
        Missing workers, pending migrations, unhealthy workers or failed probes
        produce a degraded 503 response.
    """
    db_status = "reachable"

    try:
        if db is None:
            raise RuntimeError("Database session unavailable")
        db.execute(text("SELECT 1"))
    except Exception:
        # Expose database failure without losing other health checks.
        logger.exception("Database health check failed")
        db_status = "unreachable"

    try:
        redis_ok = bool(read_cache(redis_client.ping))
        redis_status = "reachable" if redis_ok else "unreachable"
    except Exception:
        # Keep the health payload available on a failed Redis probe.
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
    principal: Principal = Depends(require_usage_admin),
    db: Session = Depends(get_db),
) -> JSONResponse:
    """Inspect service usage and configured quota estimates.

    \f

    Args:
        principal: Platform administrator or eligible administrator-owned key
            authorized for this snapshot.
        db: Session used to measure database resources and link counts.

    Returns:
        Non-cacheable JSON with best-effort provider measurements.
    """
    return JSONResponse(
        usage_snapshot(db), headers={"Cache-Control": "no-store"}
    )


@router.get("/status")
def reliability_status() -> JSONResponse:
    """Read the service controls currently visible to clients.

    \f

    Returns:
        A non-cacheable JSON snapshot of public controls.
    """
    from app.services.reliability import public_controls

    return JSONResponse(
        public_controls(), headers={"Cache-Control": "no-store"}
    )


@router.get("/livez", response_model=None)
def livez(response: Response) -> dict[str, str]:
    """Check whether the API process can respond.

    \f

    Args:
        response: Receives the deployment revision only for a lowercase
            40-digit hexadecimal commit ID.

    Returns:
        An OK status independent of database, Redis or worker readiness.
    """
    revision = os.getenv("RENDER_GIT_COMMIT", "")
    if re.fullmatch(r"[0-9a-f]{40}", revision):
        response.headers["X-Deployment-Revision"] = revision
    return {"status": "ok"}


@router.get("/health/redis", response_model=None)
def redis_health() -> dict[str, str | int]:
    """Check Redis connectivity and the number of keys in the selected
    database.

    \f

    Returns:
        Ping status and database size. A false ping with a size produces an
        error status in the body.

    Raises:
        HTTPException: 503 for a missing result or a failed probe.
    """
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
        # Map unexpected Redis probe failures to the existing 503.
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
) -> dict[str, str | int | bool | list[str] | None]:
    """Read one link, including its tags and recorded click count.

    \f

    Args:
        code: Exact code to load, including archived links.
        key: Workspace reader entitled to inspect the destination.
        db: Session for the tenant-scoped detail query.

    Returns:
        The same metadata shape as one entry in the recent links list.

    Raises:
        HTTPException: 404 for deleted, unknown or out-of-scope codes.
    """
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
) -> dict[str, str | int | bool | list[str] | None]:
    """Update selected link settings and return the saved details.

    \f

    Args:
        code: Existing code whose destination must remain unchanged.
        patch: Explicit edits, including any removals.
        key: Editor subject to creator checks unless granted link management.
        db: Session used to commit the edit and read back the result.

    Returns:
        Fresh metadata after cache eviction. A read failure can occur after the
        write committed.

    Raises:
        HTTPException: 404 for an inaccessible link, or a refusal from edit
            controls.
    """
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
) -> Response:
    """Retire a link while keeping its short code reserved.

    \f

    Args:
        code: Workspace code to retire.
        key: Editor restricted to their own links unless a manager.
        db: Session for the soft deletion committed before cache eviction.

    Returns:
        No content after a successful deletion.

    Raises:
        HTTPException: 404 if the link is absent, already deleted or outside
            edit scope.
    """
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
    """Name a key and choose one to three scopes from read, write and admin."""

    name: str = Field(min_length=1, max_length=100, pattern=r".*\S.*")
    scopes: list[Literal["read", "write", "admin"]] = Field(
        min_length=1, max_length=3
    )


@router.post("/api-keys", status_code=201, response_model=None)
def new_key(
    payload: KeyCreate,
    key: Principal = Depends(require_keys),
    db: Session = Depends(get_db),
) -> dict[str, int | str | list[str]]:
    """Issue an API key. Save the secret now because it is shown only once.

    \f

    Args:
        payload: Display name and requested scopes.
        key: Key manager. A delegated request inherits the parent key creator
            when available.
        db: Session used for creator lookup and audited key issuance.

    Returns:
        Key metadata and the newly issued secret. Each call can issue another
        credential.

    Raises:
        HTTPException: 403 after rollback if scopes exceed the creator’s
            membership.
    """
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
) -> list[dict[str, object]]:
    """List workspace API key metadata, including revoked keys.

    \f

    Args:
        key: Principal with permission to manage workspace credentials.
        db: Read session scoped to the selected tenant.

    Returns:
        Key identifiers, prefixes, scopes and lifecycle times in ID order.
        Secret material and hashes are excluded.
    """
    return list_keys(db, workspace_id=key.workspace_id)


@router.delete("/api-keys/{key_id}", status_code=204)
@router.delete("/admin/keys/{key_id}", status_code=204)
def admin_revoke(
    key_id: int,
    key: Principal = Depends(require_keys),
    db: Session = Depends(get_db),
) -> Response:
    """Revoke a workspace API key. Repeating a successful revocation is safe.

    \f

    Args:
        key_id: Numeric key identifier.
        key: Manager supplying the workspace and optional human actor.
        db: Commits a revocation and audit only on the first change.

    Returns:
        Empty 204 response for both newly and previously revoked keys.

    Raises:
        HTTPException: 404 for a missing key or a key belonging to another
            tenant.
    """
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
) -> list[dict[str, object]]:
    """List suspicious or malicious links awaiting a review decision.

    \f

    Args:
        limit: Maximum rows to return, from 1 to 100.
        offset: Number of earlier review candidates to skip.
        key: Platform reviewer authorized to see the global queue.
        db: Joins each assessment to its undeleted link in the same tenant.

    Returns:
        Oldest candidates first, including anonymous links.
    """
    return flagged(db, limit, offset, workspace_id=None)


@router.post("/admin/flagged/{code}/review", status_code=204)
def admin_review(
    code: str,
    request: ReviewRequest,
    key: Principal = Depends(require_platform_admin),
    db: Session = Depends(get_db),
) -> Response:
    """Record an allow or block decision for a link.

    \f

    Args:
        code: Global code used to derive the owning workspace.
        request: Decision to record against an existing assessment.
        key: Human moderator identified in the review and audit records.
        db: Commits the decision and audit before cache invalidation.

    Returns:
        No content. Repeated reviews can replace the previous decision.

    Raises:
        HTTPException: 404 if the link or its reviewable record cannot be
            found.
    """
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
) -> dict[str, str | datetime | None]:
    """Inspect link status without following the link or recording a click.

    \f

    Args:
        code: Validated path identifier.
        key: Reader selecting the workspace for both lookups.
        db: Reads the link and any stored verdict.

    Returns:
        Code, expiry and verdict with deletion taking precedence over archival,
        expiry and blocking. Active does not guarantee redirect access.

    Raises:
        HTTPException: 404 when no row belongs to this workspace.
    """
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
) -> dict[str, object]:
    """Inspect clicks and rate-limit rejections over completed minutes.

    \f

    Args:
        code: Global code excluding anonymous links.
        window_minutes: Number of complete minutes, from 1 to 60.
        key: Platform administrator permitted to inspect cross-tenant signals.
        db: Resolves the workspace before querying click counts.

    Returns:
        Window bounds, velocities and rejection counts with per-source
        availability. Failed data sources can yield null measurements.

    Raises:
        HTTPException: 404 for anonymous or missing links.
    """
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
def redirect(code: str, db: Session = Depends(get_db)) -> RedirectResponse:
    """Follow a short link or open its password or warning page.

    \f

    Args:
        code: Public identifier resolved independently of a signed-in session.
        db: Request session for lifecycle checks during resolution.

    Returns:
        A temporary redirect. Only the direct destination branch increments the
        redirect metric here. Password prompts disable caching.

    Raises:
        HTTPException: 404 if unavailable, 410 if expired or 451 if blocked.
    """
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
) -> dict[str, object]:
    """Inspect feature controls and recent changes.

    \f

    Args:
        response: Marks the administrative view as non-cacheable.
        principal: Platform administrator entitled to inspect all controls.
        db: Reads stored overrides and up to twenty recent events.

    Returns:
        Configured, stored and effective values with event history.

    Raises:
        HTTPException: 503 with a five-second retry delay after rollback.
    """
    response.headers["Cache-Control"] = "no-store"
    try:
        return admin_view(db)
    except Exception:
        # Roll back failed flag reads without disclosing storage details.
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
) -> dict[str, object]:
    """Set a feature control and return the updated controls.

    \f

    Args:
        name: Registered control to change.
        change: Requested value and reason.
        response: Disables caching of the refreshed view.
        principal: Platform administrator recorded on a transition.
        db: Commits the override and any transition event before reloading.

    Returns:
        Change indicator and current state. Reapplying the same value adds no
        transition event.

    Raises:
        HTTPException: A rejected change or 503 on unexpected failure. A
            failure while reloading does not undo a committed transition.
    """
    response.headers["Cache-Control"] = "no-store"
    try:
        changed = set_flag(db, name, change, str(principal.user_id))
        return {"changed": changed, **admin_view(db)}
    except HTTPException:
        raise
    except Exception:
        # Keep override failures private and clear the transaction.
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
) -> JSONResponse:
    """Read a published profile and its visible links.

    \f

    The separate Redis counter allows 120 requests per minute. A counter error
    bypasses only this cap.

    Args:
        handle: Public profile name.
        request: Context for the visitor limit where supported.
        response: Injected response. Returned JSON responses carry their own
            headers.
        db: Session for publication and visibility checks.

    Returns:
        Non-cacheable profile with a background view count, generic 404 for
        unavailable pages or 503 after a lookup failure.

    Raises:
        HTTPException: Public limiting failed or the global minute cap was
            exceeded.
    """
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
        # A failed global bio cap must not block profile reads.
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
        # Avoid exposing failed public profile queries to visitors.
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

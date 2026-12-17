"""Bio presentation; all new destinations pass through existing link\
 safety rules."""

from collections.abc import Callable
from collections.abc import Mapping
from collections.abc import Sequence
from datetime import date
from datetime import timedelta
import re
from typing import Self
import unicodedata

from fastapi import HTTPException
from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field
from pydantic import field_validator
from pydantic import model_validator
from sqlalchemy import delete
from sqlalchemy import select
from sqlalchemy.engine import Row
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.abuse.persistence import enqueue_created
from app.api.principal import Principal
from app.cache import redis_client as cache
from app.models.identity import User
from app.models.identity import Workspace
from app.models.trust import BioLink
from app.models.trust import BioPage
from app.models.url import URL
from app.models.url_verdict import URLVerdict
from app.observability.metrics import links_created_total
from app.repositories.analytics_repository import AnalyticsRepository
from app.repositories.url_repository import URLRepository
from app.schemas.url_schema import RESERVED_CODES
from app.schemas.url_schema import URLCreate
from app.services.api_keys import utcnow
from app.services.feature_flags import effective
from app.services.trust import audit
from app.services.trust import consume_creations
from app.services.trust import creation_user
from app.services.trust import destination_denied
from app.services.trust import probation
from app.services.url_service import delete_cache
from app.services.url_service import loads

THEMES = (
    "minimal-slate",
    "clean-travertine",
    "midnight-neon",
    "sunset-amber",
    "forest-emerald",
)
RESERVED = set(RESERVED_CODES) | {
    "admin",
    "support",
    "security",
    "abuse",
    "relaymark",
    "official",
    "help",
    "billing",
    "staff",
    "team",
    "root",
    "moderator",
    "administrator",
    "login",
    "signup",
    "account",
    "contact",
    "system",
    "verified",
    "www",
    "api",
    "bio",
}


def handle_value(value: str) -> str:
    if not value.isascii():
        raise ValueError("Invalid handle")
    value = value.strip().lower()
    if (
        not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", value)
        or not 3 <= len(value) <= 30
        or value.isdigit()
        or value.replace("-", "") in {s.replace("-", "") for s in RESERVED}
    ):
        raise ValueError("Invalid handle")
    return value


def text_value(value: str, maximum: int, minimum: int = 0) -> str:
    if any(
        unicodedata.category(c).startswith("C")
        or c == "\u034f"
        or "\ufe00" <= c <= "\ufe0f"
        for c in value
    ):
        raise ValueError("Unsupported text characters")
    value = unicodedata.normalize("NFC", value).strip()
    if not minimum <= len(value) <= maximum:
        raise ValueError("Invalid text length")
    if (
        re.search(r"https?\s*:", value, re.I)
        or re.search(r"[^\s@]+@[^\s@]+\.[^\s@]+", value)
        or re.search(r"(?:\+?\d[\d\s().-]{5,}\d)", value)
    ):
        raise ValueError("Contact details belong outside profile text")
    return value


class LinkInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    title: str
    short_code: str | None = None
    long_url: str | None = None
    active: bool = True

    @field_validator("title")
    @classmethod
    def title_text(cls, value):
        return text_value(value, 60, 1)

    @model_validator(mode="after")
    def one_reference(self):
        if (self.short_code is None) == (self.long_url is None):
            raise ValueError("Choose an existing link or a new destination")
        if self.short_code and not re.fullmatch(
            r"[A-Za-z0-9_-]{1,32}", self.short_code
        ):
            raise ValueError("Invalid reference")
        if self.long_url is not None:
            URLCreate.model_validate({"long_url": self.long_url})
        return self


class BioInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    handle: str
    display_name: str
    bio: str = ""
    theme: str = "minimal-slate"
    published: bool = False
    delete: bool = False
    links: list[LinkInput] = Field(default_factory=list, max_length=100)

    @field_validator("handle")
    @classmethod
    def handle_text(cls, value):
        return handle_value(value)

    @field_validator("display_name")
    @classmethod
    def name_text(cls, value):
        return text_value(value, 60, 1)

    @field_validator("bio")
    @classmethod
    def bio_text(cls, value):
        return text_value(value, 280)

    @field_validator("theme")
    @classmethod
    def theme_id(cls, value):
        if value not in THEMES:
            raise ValueError("Unknown theme")
        return value


def page_for(db, workspace):
    return db.scalar(select(BioPage).where(BioPage.workspace_id == workspace))


def live_status(row, verdict):
    if row.deleted_at:
        return "deleted"
    if row.archived_at:
        return "archived"
    if row.expires_at and row.expires_at <= utcnow():
        return "expired"
    if verdict and (
        verdict.review_decision == "block"
        or (
            verdict.verdict == "malicious"
            and verdict.review_decision != "allow"
        )
    ):
        return "blocked"
    return "active"


def page_links(db, page):
    return db.execute(
        select(BioLink, URL, URLVerdict)
        .join(URL, URL.id == BioLink.url_id)
        .outerjoin(
            URLVerdict,
            (URLVerdict.short_code == URL.short_code)
            & (URLVerdict.workspace_id == page.workspace_id),
        )
        .where(
            BioLink.page_id == page.id, URL.workspace_id == page.workspace_id
        )
        .order_by(BioLink.position, BioLink.url_id)
    ).all()


def view_key(page_id, day):
    return f"bio:views:{page_id}:{day.isoformat()}"


def count_view(page_id):
    try:
        pipe = cache.redis_client.pipeline(transaction=True)
        key = view_key(page_id, utcnow().date())
        pipe.incr(key)
        pipe.expire(key, 90 * 86400)
        pipe.execute()
    except Exception:
        pass  # Approximate counters must never affect the public response.


def daily_views(page_id):
    days = [utcnow().date() - timedelta(days=i) for i in range(29, -1, -1)]
    try:
        values = cache.redis_client.mget(
            [view_key(page_id, day) for day in days]
        )
        return [
            {"date": day.isoformat(), "views": int(value or 0)}
            for day, value in zip(days, values)
        ]
    except Exception:
        return [{"date": day.isoformat(), "views": None} for day in days]


def owner_view(db, workspace):
    page = page_for(db, workspace)
    if page is None:
        return {"page": None}
    analytics = AnalyticsRepository()
    return {
        "page": {
            "handle": page.handle,
            "display_name": page.display_name,
            "bio": page.bio,
            "theme": page.theme,
            "published": page.published,
            "disabled": page.disabled_at is not None,
            "views": daily_views(page.id),
            "links": [
                {
                    "short_code": row.short_code,
                    "title": link.title,
                    "active": link.active,
                    "status": live_status(row, verdict),
                    "clicks": analytics.get_click_count(
                        db, row.short_code, workspace_id=workspace
                    ),
                }
                for link, row, verdict in page_links(db, page)
            ],
        }
    }


def public_view(db, handle):
    page = db.scalar(select(BioPage).where(BioPage.handle == handle))
    creator = (
        db.get(User, page.created_by_user_id)
        if page and page.created_by_user_id
        else None
    )
    if (
        not creator
        or creator.suspended_at
        or creator.deleted_at
        or not effective("bio_publishing")
        or not page
        or not page.published
        or page.disabled_at
    ):
        raise HTTPException(404, "Page not found")
    return page.id, {
        "display_name": page.display_name,
        "bio": page.bio,
        "theme": page.theme,
        "links": [
            {"title": link.title, "short_code": row.short_code}
            for link, row, verdict in page_links(db, page)
            if link.active and live_status(row, verdict) == "active"
        ],
    }


def save_page(db, principal, payload, *, headers=None):
    from app.services.link_attribution import creation_attribution

    attribution = creation_attribution(principal, headers)
    from app.services.entitlements import enforce_bio_limits

    changed_codes = []
    created_count = 0
    try:
        user = creation_user(db, principal)
        workspace = db.scalar(
            select(Workspace)
            .where(Workspace.id == principal.workspace_id)
            .with_for_update()
        )
        if workspace is None:
            raise HTTPException(404, "Workspace not found")
        page = page_for(db, workspace.id)
        old_links = page_links(db, page) if page else []
        old_codes = {row.short_code: row for _, row, _ in old_links}
        if payload.delete:
            if page:
                for _, row, _ in old_links:
                    row.archived_at = utcnow()
                    changed_codes.append(row.short_code)
                audit(
                    db,
                    workspace.id,
                    "bio.deleted",
                    str(principal.id),
                    page.handle,
                )
                db.execute(delete(BioLink).where(BioLink.page_id == page.id))
                db.delete(page)
            result = {"page": None}
            db.commit()
        else:
            if payload.published and not effective("bio_publishing"):
                raise HTTPException(
                    503,
                    {
                        "code": "bio_publishing_disabled",
                        "message": "Bio publishing is temporarily disabled.",
                    },
                    headers={"Retry-After": "300"},
                )
            enforce_bio_limits(
                workspace.plan, len(payload.links), page is not None
            )
            refs = [
                link.short_code for link in payload.links if link.short_code
            ]
            if len(refs) != len(set(refs)) or any(
                code not in old_codes for code in refs
            ):
                raise HTTPException(422, "Invalid link reference")
            new_links = [
                link for link in payload.links if link.long_url is not None
            ]
            for link in new_links:
                if destination_denied(
                    db, str(URLCreate(long_url=link.long_url).long_url)
                ):
                    raise HTTPException(422, "Destination not allowed")
            if new_links:
                if not effective("link_creation"):
                    raise HTTPException(
                        503,
                        {
                            "code": "link_creation_disabled",
                            "message": (
                                "Changes are temporarily paused. "
                                "Existing links remain available."
                            ),
                        },
                        headers={"Retry-After": "300"},
                    )
                consume_creations(db, user, workspace.id, len(new_links))
            old_published = page.published if page else False
            if page is not None and page.created_by_user_id is None:
                page.created_by_user_id = user.id
            action = "bio.updated" if page else "bio.created"
            if page is None:
                page = BioPage(
                    workspace_id=workspace.id, created_by_user_id=user.id
                )
                db.add(page)
            page.handle, page.display_name, page.bio = (
                payload.handle,
                payload.display_name,
                payload.bio,
            )
            page.theme, page.published = payload.theme, payload.published
            db.flush()
            for code, row in old_codes.items():
                if code not in refs:
                    row.archived_at = utcnow()
                    changed_codes.append(code)
            db.execute(delete(BioLink).where(BioLink.page_id == page.id))
            for position, link in enumerate(payload.links):
                row = old_codes.get(link.short_code)
                if row is None:
                    destination = str(
                        URLCreate(long_url=link.long_url).long_url
                    )
                    code = URLRepository().create_with_code(
                        db,
                        destination,
                        created_by=str(principal.id),
                        workspace_id=workspace.id,
                        created_by_user_id=user.id,
                        attribution=attribution,
                    )
                    row = db.scalar(
                        select(URL).where(
                            URL.short_code == code,
                            URL.workspace_id == workspace.id,
                        )
                    )
                    enqueue_created(
                        db,
                        code,
                        workspace_id=workspace.id,
                        created_by_user_id=user.id,
                    )
                    probation(db, code, destination, user, workspace.id)
                    changed_codes.append(code)
                db.add(
                    BioLink(
                        page_id=page.id,
                        url_id=row.id,
                        title=link.title,
                        position=position,
                        active=link.active,
                    )
                )
            audit(db, workspace.id, action, str(principal.id), page.handle)
            if old_published != payload.published:
                audit(
                    db,
                    workspace.id,
                    "bio.published" if payload.published else "bio.unpublished",
                    str(principal.id),
                    page.handle,
                )
            db.flush()
            result = owner_view(db, principal.workspace_id)
            db.commit()
            created_count = len(new_links)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Handle unavailable") from None
    except Exception:
        db.rollback()
        raise
    links_created_total.inc(created_count)
    for code in changed_codes:
        loads.invalidate(code)
        delete_cache(code)
    return result


def set_disabled(db, handle, disabled):
    page = db.scalar(
        select(BioPage)
        .where(BioPage.handle == handle_value(handle))
        .with_for_update()
    )
    if page is None:
        raise ValueError("Page not found")
    page.disabled_at = utcnow() if disabled else None
    audit(
        db,
        page.workspace_id,
        "bio.disabled" if disabled else "bio.enabled",
        "cli",
        page.handle,
    )
    db.commit()

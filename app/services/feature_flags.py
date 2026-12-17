"""Environment ceilings with process-local, nonblocking runtime restrictions."""

from collections.abc import Callable
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from datetime import timezone
import logging
import threading
import time

from fastapi import HTTPException
from prometheus_client import Counter
from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field
from pydantic import field_validator
from pydantic import StrictBool
from sqlalchemy import select
from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.trust import FeatureFlag
from app.models.trust import FeatureFlagEvent

logger = logging.getLogger(__name__)
flag_refresh_failures = Counter(
    "flag_refresh_failures_total", "Flag snapshot refresh failures", ["result"]
)


@dataclass(frozen=True)
class Definition:
    name: str
    env: str
    description: str
    default: bool = True


DEFINITIONS = (
    Definition(
        "anonymous_shorten",
        "ANONYMOUS_SHORTEN_ENABLED",
        "Allow seven-day public links with Turnstile.",
        default=False,
    ),
    Definition(
        "bio_publishing",
        "BIO_PUBLISHING_ENABLED",
        "Publish public bio pages; draft editing remains available.",
    ),
    Definition(
        "signups",
        "SIGNUPS_ENABLED",
        "Provision new application accounts; existing users can still sign in.",
    ),
    Definition(
        "link_creation",
        "LINK_CREATION_ENABLED",
        "Create single links and validate or create bulk imports.",
    ),
    Definition(
        "llm",
        "LLM_ENABLED",
        "Allow model calls; heuristic safety checks remain active.",
    ),
    Definition(
        "bulk_import", "BULK_IMPORT_ENABLED", "Validate and create CSV imports."
    ),
    Definition(
        "password_links_set",
        "PASSWORD_LINKS_ENABLED",
        "Set or change link passwords; removal and unlock remain available.",
    ),
)


def registry(definitions: tuple[Definition, ...]) -> dict[str, Definition]:
    result = {item.name: item for item in definitions}
    if len(result) != len(definitions) or any(
        not item.name
        or not item.description
        or type(item.default) is not bool
        or not hasattr(settings, item.env)
        for item in definitions
    ):
        raise ValueError("Invalid feature-flag registry")
    return result


REGISTRY = registry(DEFINITIONS)


def load_snapshot() -> dict[str, bool]:
    from app.db.database import SessionLocal

    if SessionLocal is None:
        raise RuntimeError("Database unavailable")
    with SessionLocal() as db:
        if db.get_bind().dialect.name == "postgresql":
            timeout = int(settings.FLAGS_STATEMENT_TIMEOUT_MS)
            db.execute(text(f"SET LOCAL statement_timeout = '{timeout}ms'"))
        return {
            name: enabled
            for name, enabled in db.execute(
                select(FeatureFlag.name, FeatureFlag.enabled).where(
                    FeatureFlag.name.in_(REGISTRY)
                )
            ).all()
        }


class Snapshot:
    def __init__(
        self,
        loader: Callable[[], Mapping[str, bool]] = load_snapshot,
        clock: Callable[[], float] = time.monotonic,
    ):
        self.loader, self.clock = loader, clock
        self.values: dict[str, bool] = {}
        self.next_refresh = float("-inf")
        self.last_warning = float("-inf")
        self._lock = threading.Lock()
        self._flight = threading.Lock()
        self._generation = 0
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def effective(self, name: str) -> bool:
        definition = REGISTRY[name]
        return bool(
            getattr(settings, definition.env, definition.default)
        ) and self.values.get(name, True)

    def publish(self, name: str, enabled: bool) -> None:
        with self._lock:
            self.values = {**self.values, name: enabled}
            self._generation += 1

    def refresh(self, *, force: bool = False) -> bool:
        if not self._flight.acquire(blocking=False):
            return False
        try:
            now = self.clock()
            if not force and now < self.next_refresh:
                return False
            self.next_refresh = now + settings.FLAGS_CACHE_TTL_SECONDS
            generation = self._generation
            try:
                values = dict(self.loader())
                if any(
                    name not in REGISTRY or type(value) is not bool
                    for name, value in values.items()
                ):
                    raise ValueError("Invalid snapshot")
                with self._lock:
                    # An older in-flight SELECT must not undo a committed
                    # local PATCH.
                    if generation == self._generation:
                        self.values = values
                return True
            except Exception:
                self.next_refresh = (
                    self.clock() + settings.FLAGS_CACHE_TTL_SECONDS
                )
                flag_refresh_failures.labels("unavailable").inc()
                if now - self.last_warning >= 600:
                    logger.warning(
                        "Feature flag refresh unavailable; "
                        "retaining snapshot or environment defaults"
                    )
                    self.last_warning = now
                return False
        finally:
            self._flight.release()

    def _run(self) -> None:
        while not self._stop.is_set():
            self.refresh()
            self._stop.wait(max(0.05, self.next_refresh - self.clock()))

    def start(self) -> None:
        try:
            if self._thread is not None and self._thread.is_alive():
                return
            self._stop.clear()
            self._thread = threading.Thread(
                target=self._run, name="feature-flags-refresh", daemon=True
            )
            self._thread.start()
        except Exception:
            logger.warning(
                "Feature flag refresher could not start; "
                "environment or snapshot retained"
            )

    def stop(self) -> None:
        self._stop.set()
        try:
            if self._thread is not None:
                # Pool acquisition (5s), connect (5s), statement (<=2s), margin.
                self._thread.join(timeout=13)
        except Exception:
            logger.warning("Feature flag refresher shutdown incomplete")


snapshot = Snapshot()


def effective(name: str) -> bool:
    return snapshot.effective(name)


class FlagChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: StrictBool
    reason: str = Field(min_length=1, max_length=200, strict=True)

    @field_validator("reason")
    @classmethod
    def nonblank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("A reason is required")
        return value


def set_flag(db: Session, name: str, change: FlagChange, actor: str) -> bool:
    if name not in REGISTRY:
        raise HTTPException(404, "Flag not found")
    try:
        insert = (
            pg_insert
            if db.get_bind().dialect.name == "postgresql"
            else sqlite_insert
        )
        db.execute(
            insert(FeatureFlag)
            .values(name=name, enabled=True)
            .on_conflict_do_nothing()
        )
        row = db.scalar(
            select(FeatureFlag)
            .where(FeatureFlag.name == name)
            .with_for_update()
        )
        assert row is not None
        changed = row.enabled != change.enabled
        if changed:
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            db.add(
                FeatureFlagEvent(
                    flag=name,
                    old_value=row.enabled,
                    new_value=change.enabled,
                    reason=change.reason,
                    actor_user_id=actor,
                    created_at=now,
                )
            )
            row.enabled, row.updated_at, row.updated_by = (
                change.enabled,
                now,
                actor,
            )
        db.commit()
    except Exception:
        db.rollback()
        raise
    snapshot.publish(name, change.enabled)
    return changed


def admin_view(db: Session) -> dict:
    rows = {
        row.name: row
        for row in db.scalars(
            select(FeatureFlag).where(FeatureFlag.name.in_(REGISTRY))
        )
    }
    events = list(
        db.scalars(
            select(FeatureFlagEvent)
            .order_by(FeatureFlagEvent.id.desc())
            .limit(20)
        )
    )
    return {
        "flags": [
            {
                "name": d.name,
                "description": d.description,
                "environment_enabled": bool(
                    getattr(settings, d.env, d.default)
                ),
                "database_enabled": (
                    rows[d.name].enabled if d.name in rows else True
                ),
                "effective": bool(getattr(settings, d.env, d.default))
                and (rows[d.name].enabled if d.name in rows else True),
                "updated_at": (
                    rows[d.name].updated_at
                    if d.name in rows and rows[d.name].updated_by
                    else None
                ),
                "actor_label": (
                    rows[d.name].updated_by if d.name in rows else None
                ),
            }
            for d in DEFINITIONS
        ],
        "read_only_mode": settings.READ_ONLY_MODE,
        "events": [
            {
                "id": e.id,
                "flag": e.flag,
                "old_value": e.old_value,
                "new_value": e.new_value,
                "reason": e.reason,
                "actor_label": e.actor_user_id,
                "created_at": e.created_at,
            }
            for e in events
        ],
    }

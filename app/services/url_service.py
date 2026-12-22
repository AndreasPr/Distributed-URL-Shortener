"""Create, resolve and maintain workspace links.

Management operations use tenant and ownership filters. Public resolution
uses a globally unique code and checks current database policy even after
a destination cache hit. Request authorization stays with the caller.
"""

from dataclasses import dataclass
from datetime import datetime
from datetime import timezone
import json
import logging
import time
from urllib.parse import urlsplit

from opentelemetry import trace
from pydantic import HttpUrl
from sqlalchemy.orm import Session

from app.abuse.heuristics import Features
from app.abuse.persistence import enforce
from app.abuse.persistence import enqueue_created
from app.api.principal import Principal
from app.cache.redis_client import acquire_lock
from app.cache.redis_client import get_cache
from app.cache.redis_client import invalidate_cache as delete_cache
from app.cache.redis_client import release_lock
from app.cache.redis_client import set_cache
from app.cache.singleflight import SingleFlight
from app.kafka.producer import publish_click_event
from app.models.identity import ANONYMOUS_WORKSPACE_ID
from app.models.identity import DEFAULT_WORKSPACE_ID
from app.observability.metrics import cache_fallback_total
from app.observability.metrics import cache_lock_wait_total
from app.observability.metrics import links_created_total
from app.observability.metrics import negative_cache_hits_total
from app.observability.metrics import track_shorten_latency
from app.repositories.url_repository import URLRepository
from app.schemas.url_schema import URLPatch
from app.services.code_generator import CodeGenerator
from app.services.link_attribution import Attribution

logger = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)


def _record_url_origin(span: trace.Span, url: str) -> None:
    """Attach only the parsed scheme and available host to a trace.

    Args:
        span: Active operation span.
        url: Destination whose path and query must remain private. Parsing
            errors leave the span unchanged.
    """
    try:
        parsed = urlsplit(url)
        host = parsed.hostname
    except ValueError:
        return
    span.set_attribute("url.scheme", parsed.scheme)
    if host:
        span.set_attribute("url.host", host)


class LinkPasswordRequired(ValueError):
    """A destination must not be disclosed before password verification."""


class LinkReviewRequired(ValueError):
    """Protected suspicious links require an explicit admin allow decision."""


class LinkExpiredError(ValueError):
    """The destination is no longer available because it expired."""


@dataclass(frozen=True)
class Destination:
    """Share an immutable lookup result across overlapping requests.

    Attributes:
        long_url: Destination text or None for a known missing link.
        expires_at: Optional naive UTC deadline, checked again at resolution.
    """

    long_url: str | None
    expires_at: datetime | None = None


loads: SingleFlight[Destination] = SingleFlight()
NEGATIVE_TTL = 30
LOCK_WAIT_SECONDS = 0.2


def _decode_cache(raw: object) -> Destination | None:
    """Distinguish a cache miss from a still-valid negative entry.

    Args:
        raw: Cache response, accepted only as text or bytes.

    Returns:
        A destination for a supported entry, including a counted negative
        hit for a live missing marker. Legacy, malformed and stale negative
        entries return None so the caller can reload them.
    """
    if not isinstance(raw, (str, bytes)):
        return None
    try:
        value = json.loads(raw)
        if not isinstance(value, dict) or value.get("version") != 1:
            return None
        if value.get("kind") == "missing":
            if float(value["until"]) > time.time():
                negative_cache_hits_total.inc()
                return Destination(None)
            return None
        if value.get("kind") == "url" and isinstance(value.get("url"), str):
            expiry = value.get("expires_at")
            parsed = (
                datetime.fromisoformat(expiry) if expiry is not None else None
            )
            if parsed is not None and parsed.tzinfo is not None:
                return None
            return Destination(value["url"], parsed)
    except (ValueError, TypeError, KeyError, UnicodeError):
        pass
    # Legacy raw URL entries are reloaded and upgraded, never blindly trusted.
    return None


class URLService:
    """Coordinate link transactions and globally keyed redirect lookups.

    Overlapping reads share in-flight results within a process. Every request
    supplies its own session and checks the current lifecycle separately.

    Attributes:
        repo: Link repository with the configured candidate generator.
        CACHE_TTL: Base positive cache lifetime in seconds before adjustment.
    """

    def __init__(self, generator: CodeGenerator | None = None) -> None:
        """Prepare a repository without binding it to a request session.

        Args:
            generator: Candidate source for links without custom aliases.
        """
        self.repo = URLRepository(generator)
        self.CACHE_TTL = 86400

    def shorten(
        self,
        db: Session,
        long_url: str | HttpUrl,
        custom_alias: str | None = None,
        expires_at: datetime | None = None,
        created_by: str | None = None,
        *,
        workspace_id: str = DEFAULT_WORKSPACE_ID,
        created_by_user_id: str | None = None,
        password: str | None = None,
        attribution: Attribution = Attribution(),
        anonymous_screen: Features | None = None,
    ) -> str:
        """Reserve a code and commit the link with its pending review work.

        The caller authorizes creation and reserves applicable quota. Password
        setup stages an audit event. Anonymous links require screening and
        identified creators may receive an initial probation verdict. The commit
        includes pending session work. Creation metrics and cache invalidation
        follow it, so retrying after commit can create a second link.

        Args:
            db: Write session the caller must roll back on pre-commit failure.
            long_url: Validated destination to store.
            custom_alias: Globally unique code requested by the creator.
            expires_at: Optional aware deadline converted to naive UTC.
            created_by: Caller identifier used for ownership and audit.
            workspace_id: Tenant receiving the link.
            created_by_user_id: Human creator or key owner when known.
            password: Optional text to hash before reserving a code.
            attribution: Creation channel and optional display label.
            anonymous_screen: Screening result for anonymous writes.

        Returns:
            The committed short code.

        Raises:
            AliasTakenError: The requested alias is unavailable.
            CodeGenerationExhausted: No candidate could be reserved.
            RuntimeError: The inserted password link cannot be reloaded.
            ValueError: Invalid password or missing or unacceptable screening.
            HTTPException: Password setup is paused or hashing slots are full.
            SQLAlchemyError: The database could not complete the write.
        """
        from app.services.link_passwords import hash_password
        from app.services.link_passwords import require_workspace_enabled

        encoded = None
        if password is not None:
            require_workspace_enabled(db, workspace_id)
            encoded = hash_password(password)
        with tracer.start_as_current_span("url.shorten") as span:
            if workspace_id != ANONYMOUS_WORKSPACE_ID:
                _record_url_origin(span, str(long_url))
            long_url_str = str(long_url)
            with track_shorten_latency():
                expiry = (
                    expires_at.astimezone(timezone.utc).replace(tzinfo=None)
                    if expires_at
                    else None
                )
                code = self.repo.create_with_code(
                    db,
                    long_url_str,
                    custom_alias,
                    expiry,
                    created_by=created_by,
                    workspace_id=workspace_id,
                    created_by_user_id=created_by_user_id,
                    attribution=attribution,
                )
                if encoded is not None:
                    from app.services.trust import audit

                    row = self.repo.get_for_edit(
                        db, code, workspace_id=workspace_id
                    )
                    if row is None:
                        raise RuntimeError(
                            "Password-protected link missing after insertion"
                        )
                    row.password_hash = encoded
                    row.password_set_at = datetime.now(timezone.utc).replace(
                        tzinfo=None
                    )
                    audit(
                        db,
                        workspace_id,
                        "link.password_set",
                        created_by,
                        code,
                        created_by_user_id,
                    )
                enqueue_created(
                    db,
                    code,
                    workspace_id=workspace_id,
                    created_by_user_id=created_by_user_id,
                )
                if workspace_id == ANONYMOUS_WORKSPACE_ID:
                    from app.core.config import settings
                    from app.models.url_verdict import URLVerdict

                    if (
                        anonymous_screen is None
                        or anonymous_screen.score >= settings.ABUSE_GRAY_HIGH
                    ):
                        raise ValueError("Anonymous screening required")
                    if anonymous_screen.score >= settings.ABUSE_GRAY_LOW:
                        db.add(
                            URLVerdict(
                                short_code=code,
                                workspace_id=workspace_id,
                                verdict="suspicious",
                                score=anonymous_screen.score,
                                reasons=anonymous_screen.reasons,
                                source="heuristic",
                            )
                        )
                if created_by_user_id:
                    from app.models.identity import User
                    from app.services.trust import probation

                    user = db.get(User, created_by_user_id)
                    if user:
                        probation(db, code, long_url_str, user, workspace_id)
                db.commit()
                links_created_total.inc()
                loads.invalidate(code)
                delete_cache(code)
                return code

    def resolve(
        self,
        db: Session,
        code: str,
        *,
        acknowledged: bool = False,
        password_verified: bool = False,
    ) -> str | None:
        """Release a destination after checking current restrictions.

        A shared lookup can supply the destination but cannot authorize release.
        Each request checks lifecycle, denylist and moderation separately.
        A click is attempted after access checks and before the final expiry
        check. Publication failure is logged without cancelling the redirect.

        Args:
            db: Read session managed by the caller, including on cache hits.
            code: Globally unique public identifier.
            acknowledged: Visitor accepted a warning on an unprotected link.
            password_verified: Caller already verified the protected link.

        Returns:
            Destination text or None for a missing, deleted or archived link.

        Raises:
            LinkExpiredError: The expiry deadline has passed.
            LinkBlockedError: Destination policy or moderation blocks access.
            LinkWarningError: The visitor must acknowledge an unprotected link.
            LinkPasswordRequired: A protected link needs verification.
            LinkReviewRequired: A verified protected link still needs review.
            SQLAlchemyError: A required database check failed.
        """
        with tracer.start_as_current_span("url.resolve") as span:
            destination = loads.run(code, lambda: self._load(db, code))
            if destination.long_url is None:
                return None
            lifecycle = self.repo.get_public_lifecycle(db, code)
            if (
                lifecycle is None
                or lifecycle[0] is not None
                or lifecycle[2] is not None
            ):
                return None
            self._check_expiry(lifecycle[1])
            protected = lifecycle[3]
            from app.abuse.persistence import LinkBlockedError
            from app.abuse.persistence import LinkWarningError
            from app.services.trust import destination_denied

            if destination_denied(db, destination.long_url):
                raise LinkBlockedError("Destination blocked")
            try:
                enforce(db, code, acknowledged=acknowledged and not protected)
            except LinkWarningError:
                if protected:
                    if not password_verified:
                        raise LinkPasswordRequired() from None
                    raise LinkReviewRequired() from None
                raise
            if protected and not password_verified:
                raise LinkPasswordRequired()
            self._check_expiry(lifecycle[1])
            self._record_click(code)
            self._check_expiry(lifecycle[1])
            _record_url_origin(span, destination.long_url)
            return destination.long_url

    def _cached_destination(self, db: Session, code: str) -> Destination | None:
        """Check database lifecycle before reusing a positive cache entry.

        Args:
            db: Session for current visibility and expiry.
            code: Global cache key and database lookup code.

        Returns:
            None to reload, a missing marker for a negative hit or hidden row,
            or cached text paired with the database deadline. Hidden positive
            entries are evicted.
        """
        entry = _decode_cache(get_cache(code))
        if entry is None or entry.long_url is None:
            return entry
        # Positive hits retain Step 1.3's fail-closed deletion guarantee.
        lifecycle = self.repo.get_public_lifecycle(db, code)
        if (
            lifecycle is None
            or lifecycle[0] is not None
            or lifecycle[2] is not None
        ):
            delete_cache(code)
            return Destination(None)
        return Destination(entry.long_url, lifecycle[1])

    def _load(self, db: Session, code: str) -> Destination:
        """Load one code and publish cache entries only while holding its lease.

        Wait briefly for another loader to populate Redis. A timeout or missing
        Redis connection falls back to the database. Only the lease holder
        caches misses or eligible destinations and releases its lease on exit.

        Args:
            db: Caller’s read session for lifecycle and destination queries.
            code: Global code shared by the cache and repository.

        Returns:
            A destination or missing marker subject to caller access checks.

        Raises:
            SQLAlchemyError: The database lookup failed.
        """
        cached = self._cached_destination(db, code)
        if cached is not None:
            return cached
        token, reachable = acquire_lock(code)
        if token is None and reachable:
            cache_lock_wait_total.inc()
            deadline = time.monotonic() + LOCK_WAIT_SECONDS
            while time.monotonic() < deadline:
                time.sleep(0.01)
                cached = self._cached_destination(db, code)
                if cached is not None:
                    return cached
            # Lease/load may be stalled. Do not make Redis a hard dependency.
            cache_fallback_total.inc()
        elif not reachable:
            cache_fallback_total.inc()
        try:
            if token is not None:
                # Another loader may have filled the cache before SET NX won.
                cached = self._cached_destination(db, code)
                if cached is not None:
                    return cached
            row = self.repo.get_public_by_code(db, code)
            if (
                row is None
                or row.deleted_at is not None
                or row.archived_at is not None
            ):
                result = Destination(None)
                if token is not None:
                    set_cache(
                        code,
                        json.dumps(
                            {
                                "version": 1,
                                "kind": "missing",
                                "until": time.time() + NEGATIVE_TTL,
                            }
                        ),
                        ttl=NEGATIVE_TTL,
                        lock_token=token,
                        jitter=False,
                    )
                return result
            result = Destination(row.long_url, row.expires_at)
            if token is not None:
                expiry_ms = (
                    int(
                        row.expires_at.replace(tzinfo=timezone.utc).timestamp()
                        * 1000
                    )
                    if row.expires_at is not None
                    else None
                )
                # Do not populate an expired/subsecond entry.
                if (
                    expiry_ms is None
                    or expiry_ms - int(time.time() * 1000) >= 1000
                ):
                    set_cache(
                        code,
                        json.dumps(
                            {
                                "version": 1,
                                "kind": "url",
                                "url": row.long_url,
                                "expires_at": (
                                    row.expires_at.isoformat()
                                    if row.expires_at
                                    else None
                                ),
                            }
                        ),
                        ttl=self.CACHE_TTL,
                        expires_at_ms=expiry_ms,
                        lock_token=token,
                    )
            return result
        finally:
            if token is not None:
                release_lock(code, token)

    @staticmethod
    def _check_expiry(expires_at: datetime | None) -> None:
        """Refuse release at or after the link deadline.

        Args:
            expires_at: Naive UTC deadline or None for an indefinite link.

        Raises:
            LinkExpiredError: The current UTC time has reached the deadline.
        """
        if expires_at is not None and expires_at <= datetime.now(
            timezone.utc
        ).replace(tzinfo=None):
            raise LinkExpiredError("Link has expired")

    def delete(
        self,
        db: Session,
        code: str,
        *,
        workspace_id: str = DEFAULT_WORKSPACE_ID,
        user_id: str | None = None,
        api_key_id: int | None = None,
    ) -> bool:
        """Commit a soft deletion before evicting the code from shared lookups.

        Args:
            db: Write session committed only on a successful transition.
            code: Link to retire.
            workspace_id: Authorized workspace for the deletion.
            user_id: Optional creator restriction for a user request.
            api_key_id: Optional issuing key restriction for a key request.

        Returns:
            True on deletion. Missing, previously deleted or out-of-scope links
            return False without a commit.
        """
        if not self.repo.soft_delete(
            db,
            code,
            workspace_id=workspace_id,
            user_id=user_id,
            api_key_id=api_key_id,
        ):
            return False
        db.commit()
        loads.invalidate(code)
        delete_cache(code)
        return True

    def update(
        self, db: Session, code: str, patch: URLPatch, principal: Principal
    ) -> bool:
        """Apply the submitted fields under a workspace-scoped edit lock.

        Managers may edit across the tenant. Other callers are restricted by
        creator or key. Password removal works while setting is paused.
        Password edits clear the old counter before commit, which a rollback
        cannot undo. Commit metadata and audit events together before eviction.

        Args:
            db: Write session whose caller handles rollback on errors.
            code: Link selected for editing.
            patch: Validated changes. Omitted fields retain their stored values.
            principal: Caller already authorized to edit within the workspace.

        Returns:
            False if no editable row matches, otherwise True after commit.

        Raises:
            HTTPException: Password setup is disabled, hashing capacity is
                exhausted or the previous counter cannot be cleared.
            ValueError: The supplied password fails validation.
            SQLAlchemyError: The locked read or write fails.
        """
        from app.services.trust import audit

        row = self.repo.get_for_edit(
            db,
            code,
            workspace_id=principal.workspace_id,
            user_id=(
                principal.user_id
                if not principal.allows("links:manage")
                else None
            ),
            api_key_id=(
                principal.api_key_id
                if not principal.allows("links:manage")
                and principal.user_id is None
                else None
            ),
        )
        if row is None:
            return False
        fields = patch.model_fields_set
        if "password" in fields:
            from app.services.link_passwords import attempts
            from app.services.link_passwords import hash_password
            from app.services.link_passwords import require_workspace_enabled

            if patch.password is not None:
                require_workspace_enabled(db, principal.workspace_id)
            encoded = (
                hash_password(patch.password)
                if patch.password is not None
                else None
            )
            attempts.clear(code, row.password_hash)
            row.password_hash = encoded
            row.password_set_at = (
                datetime.now(timezone.utc).replace(tzinfo=None)
                if encoded
                else None
            )
            audit(
                db,
                principal.workspace_id,
                "link.password_set" if encoded else "link.password_removed",
                str(principal.id),
                code,
                row.created_by_user_id,
            )
        if "title" in fields:
            row.title = patch.title
        if "expires_at" in fields:
            row.expires_at = (
                patch.expires_at.astimezone(timezone.utc).replace(tzinfo=None)
                if patch.expires_at
                else None
            )
        if "tags" in fields:
            self.repo.replace_tags(
                db, row.id, patch.tags, workspace_id=principal.workspace_id
            )
        if fields - {"archived", "password"}:
            audit(
                db,
                principal.workspace_id,
                "link.updated",
                str(principal.id),
                code,
                row.created_by_user_id,
            )
        if "archived" in fields and patch.archived != (
            row.archived_at is not None
        ):
            row.archived_at = (
                datetime.now(timezone.utc).replace(tzinfo=None)
                if patch.archived
                else None
            )
            audit(
                db,
                principal.workspace_id,
                "link.archived" if patch.archived else "link.restored",
                str(principal.id),
                code,
                row.created_by_user_id,
            )
        db.commit()
        loads.invalidate(code)
        delete_cache(code)
        return True

    def _record_click(self, short_code: str) -> None:
        """Attempt click publication without propagating publisher failures.

        Args:
            short_code: Resolved code to include in the event. Repeated calls
                represent separate click attempts.
        """
        try:
            publish_click_event(short_code)
        except Exception:
            # A lost click must not prevent a redirect.
            logger.exception(
                "Failed to record click for short_code=%s", short_code
            )

    def list_recent_urls(
        self,
        db: Session,
        limit: int = 20,
        *,
        workspace_id: str = DEFAULT_WORKSPACE_ID,
        q: str | None = None,
        tag: str | None = None,
        status: str = "active",
        offset: int = 0,
        created_via: str | None = None,
    ) -> list[dict[str, str | int | bool | list[str] | None]]:
        """Read a workspace page with click counts and tags for the dashboard.

        Args:
            db: Caller-managed session for aggregate and tag reads.
            limit: Maximum results in the page.
            workspace_id: Tenant the caller is authorized to read.
            q: Optional literal substring of code, title or destination.
            tag: Optional normalized label to match exactly.
            status: Archive filter independent of the expiry deadline.
            offset: Number of matching links to skip.
            created_via: Origin filter. Unknown selects absent attribution.

        Returns:
            Undeleted rows ordered newest first, including password presence
            without the stored hash.
        """
        return self.repo.list_recent(
            db,
            limit=limit,
            workspace_id=workspace_id,
            q=q,
            tag=tag,
            status=status,
            offset=offset,
            created_via=created_via,
        )

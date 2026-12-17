"""Reserve global short codes and query link state within a workspace.

The caller owns authorization, transaction boundaries and cache eviction.
Only the public resolvers intentionally omit tenant filtering on reads.
"""

from datetime import datetime
from datetime import timezone

from sqlalchemy import and_
from sqlalchemy import func
from sqlalchemy import or_
from sqlalchemy import true
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models.analytics import Analytics
from app.models.url import LinkTag
from app.models.url import URL
from app.schemas.url_schema import RESERVED_CODES
from app.services.code_generator import CodeGenerator
from app.services.code_generator import RandomCodeGenerator
from app.services.link_attribution import Attribution

MAX_CODE_ATTEMPTS = 10


class AliasTakenError(ValueError):
    """The requested alias is already allocated, including deleted links."""


class CodeGenerationExhausted(RuntimeError):
    """No candidate could be reserved within the bounded attempt budget."""


class URLRepository:
    """Use constraints for allocation and row locks for lifecycle reads.

    Pass a session local to the current transaction. Concurrent callers
    sharing a repository also share its generator.

    Attributes:
        generator: Candidate source used when the caller supplies no alias.
    """

    def __init__(self, generator: CodeGenerator | None = None) -> None:
        """Use a random code source unless the caller provides a generator."""
        self.generator = (
            generator if generator is not None else RandomCodeGenerator()
        )

    def create_with_code(
        self,
        db: Session,
        long_url: str,
        custom_alias: str | None = None,
        expires_at: datetime | None = None,
        created_by: str | None = None,
        *,
        workspace_id: str,
        created_by_user_id: str | None = None,
        attribution: Attribution = Attribution(),
    ) -> str:
        """Reserve a globally unique code in the caller's transaction.

        Generated candidates can collide and be retried. Repeating the whole
        call can allocate another code. Even a deleted row keeps its alias.

        Args:
            db: Session responsible for committing the reservation.
            long_url: Validated destination to store.
            custom_alias: Exact case-sensitive candidate, or None to generate.
            expires_at: Optional redirect deadline in database time.
            created_by: Optional creator string for key-based ownership.
            workspace_id: Authorized tenant receiving the link.
            created_by_user_id: Human creator when known.
            attribution: Origin fields recorded with the insertion.

        Returns:
            The code accepted by the unique constraint.

        Raises:
            AliasTakenError: The requested alias already exists.
            CodeGenerationExhausted: No usable code within the attempt limit.
                Reserved candidates also consume attempts.
        """
        for _ in range(MAX_CODE_ATTEMPTS):
            code = (
                custom_alias
                if custom_alias is not None
                else self.generator.generate()
            )
            if code.lower() in RESERVED_CODES:
                continue
            statement = (
                insert(URL)
                .values(
                    long_url=long_url,
                    short_code=code,
                    expires_at=expires_at,
                    created_by=created_by,
                    workspace_id=workspace_id,
                    created_by_user_id=created_by_user_id,
                    **attribution.fields(),
                )
                .on_conflict_do_nothing(index_elements=[URL.short_code])
                .returning(URL.short_code)
            )
            if db.execute(statement).scalar_one_or_none() is not None:
                return code
            if custom_alias is not None:
                raise AliasTakenError("Alias is already taken")
        raise CodeGenerationExhausted(
            "Short-code allocation attempts exhausted"
        )

    def replace_tags(
        self, db: Session, url_id: int, tags: list[str], *, workspace_id: str
    ) -> None:
        """Delete matching tags and stage replacements without committing.

        Args:
            db: Session that must flush additions before reading them back.
            url_id: Link already checked for membership in the tenant.
            tags: Distinct normalized labels, or an empty list to clear them.
            workspace_id: Tenant used for both deletion and insertion.
        """
        db.query(LinkTag).filter(
            LinkTag.url_id == url_id, LinkTag.workspace_id == workspace_id
        ).delete(synchronize_session=False)
        db.add_all(
            [
                LinkTag(url_id=url_id, workspace_id=workspace_id, tag=tag)
                for tag in tags
            ]
        )

    def get_by_code(
        self, db: Session, code: str, *, workspace_id: str
    ) -> URL | None:
        """Refresh a tenant link under a shared row lock where supported.

        Args:
            db: Session holding the lock until transaction end.
            code: Exact short code.
            workspace_id: Authorized workspace.

        Returns:
            The matching row even if deleted or expired, or None outside scope.
        """
        return (
            db.query(URL)
            .populate_existing()
            .filter(URL.short_code == code, URL.workspace_id == workspace_id)
            .with_for_update(read=True)
            .first()
        )

    def get_public_lifecycle(
        self, db: Session, code: str
    ) -> tuple[datetime | None, datetime | None, datetime | None, bool] | None:
        """Check a cached redirect against current state under a shared lock.

        Args:
            db: Redirect session holding the lock through the decision.
            code: Globally unique code, without a workspace restriction.

        Returns:
            Deletion, expiry and archival times plus a password-present bit,
            or None if the link does not exist. No destination is fetched.
        """
        row = (
            db.query(
                URL.deleted_at,
                URL.expires_at,
                URL.archived_at,
                URL.password_hash.is_not(None).label("protected"),
            )
            .filter(URL.short_code == code)
            .with_for_update(read=True)
            .first()
        )
        return (
            None
            if row is None
            else (
                row.deleted_at,
                row.expires_at,
                row.archived_at,
                row.protected,
            )
        )

    def get_for_edit(
        self,
        db: Session,
        code: str,
        *,
        workspace_id: str,
        user_id: str | None = None,
        api_key_id: int | None = None,
    ) -> URL | None:
        """Lock a non-deleted tenant link for a pending mutation.

        Args:
            db: Transaction that will apply or abandon the edit.
            code: Link to lock exclusively where supported.
            workspace_id: Authorized workspace.
            user_id: Restrict to this human creator when present.
            api_key_id: Restrict by key only when no user ID is supplied.

        Returns:
            The refreshed row or None on any mismatch. Omit both creator
            filters only for callers already authorized to edit any tenant link.
        """
        query = (
            db.query(URL)
            .populate_existing()
            .filter(
                URL.short_code == code,
                URL.workspace_id == workspace_id,
                URL.deleted_at.is_(None),
            )
        )
        if user_id is not None:
            query = query.filter(URL.created_by_user_id == user_id)
        elif api_key_id is not None:
            query = query.filter(URL.created_by == str(api_key_id))
        return query.with_for_update().first()

    def soft_delete(
        self,
        db: Session,
        code: str,
        *,
        workspace_id: str,
        user_id: str | None = None,
        api_key_id: int | None = None,
    ) -> bool:
        """Mark a matching row deleted once without freeing its code.

        Args:
            db: Caller transaction. Loaded objects are not synchronized.
            code: Exact code to retire.
            workspace_id: Authorized tenant, required even for administrators.
            user_id: Optional creator restriction taking priority over the key.
            api_key_id: Optional key restriction. Without either filter the
                caller must have workspace-wide deletion rights.

        Returns:
            True only for the first matching update. Retries return False.
        """
        changed = (
            db.query(URL)
            .filter(
                URL.short_code == code,
                URL.deleted_at.is_(None),
                URL.workspace_id == workspace_id,
                (
                    URL.created_by_user_id == user_id
                    if user_id is not None
                    else (
                        URL.created_by == str(api_key_id)
                        if api_key_id is not None
                        else true()
                    )
                ),
            )
            .update(
                {
                    URL.deleted_at: datetime.now(timezone.utc).replace(
                        tzinfo=None
                    )
                },
                synchronize_session=False,
            )
        )
        return bool(changed)

    def list_recent(
        self,
        db: Session,
        limit: int = 20,
        *,
        workspace_id: str,
        q: str | None = None,
        tag: str | None = None,
        status: str = "active",
        offset: int = 0,
        code: str | None = None,
        created_via: str | None = None,
    ) -> list[dict[str, str | int | bool | list[str] | None]]:
        """Page through undeleted links with workspace click counts and tags.

        Args:
            db: Read session for the aggregate and subsequent tag lookup.
            limit: Maximum links in the page.
            workspace_id: Authorized tenant for links, tags and clicks.
            q: Literal case-insensitive substring of code, title or destination.
            tag: Exact normalized label to require.
            status: Active excludes archived rows, all includes both states,
                and other values select archived rows. Expiry is independent.
            offset: Number of matching links to skip.
            code: Optional exact match for a detail view.
            created_via: Origin filter. The unknown category selects SQL nulls.

        Returns:
            Newest links first with descending ID as the tie breaker. Each
            entry includes sorted tags and password presence without the hash.
        """
        query = (
            db.query(URL, func.count(Analytics.id).label("click_count"))
            .outerjoin(
                Analytics,
                and_(
                    URL.short_code == Analytics.short_code,
                    Analytics.workspace_id == workspace_id,
                ),
            )
            .filter(URL.deleted_at.is_(None), URL.workspace_id == workspace_id)
        )
        if created_via is not None:
            query = query.filter(
                URL.created_via.is_(None)
                if created_via == "unknown"
                else URL.created_via == created_via
            )
        if status != "all":
            query = query.filter(
                URL.archived_at.is_(None)
                if status == "active"
                else URL.archived_at.is_not(None)
            )
        if code is not None:
            query = query.filter(URL.short_code == code)
        if q:
            # Escaped bound value, never SQL interpolation. ! is our
            # explicit escape.
            pattern = (
                "%"
                + q.replace("!", "!!").replace("%", "!%").replace("_", "!_")
                + "%"
            )
            query = query.filter(
                or_(
                    *(
                        column.ilike(pattern, escape="!")
                        for column in (URL.short_code, URL.title, URL.long_url)
                    )
                )
            )
        if tag:
            query = query.filter(
                URL.id.in_(
                    db.query(LinkTag.url_id).filter(
                        LinkTag.workspace_id == workspace_id, LinkTag.tag == tag
                    )
                )
            )
        rows = (
            query.group_by(URL.id)
            .order_by(URL.created_at.desc(), URL.id.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )
        ids = [row.id for row, _ in rows]
        tags: dict[int, list[str]] = {id_: [] for id_ in ids}
        if ids:
            for item in (
                db.query(LinkTag)
                .filter(
                    LinkTag.workspace_id == workspace_id,
                    LinkTag.url_id.in_(ids),
                )
                .order_by(LinkTag.tag)
            ):
                tags[item.url_id].append(item.tag)

        def iso(value: datetime | None) -> str | None:
            return (
                value.replace(tzinfo=timezone.utc).isoformat()
                if value
                else None
            )

        return [
            {
                "short_code": row.short_code,
                "long_url": row.long_url,
                "created_at": (
                    row.created_at.isoformat() if row.created_at else None
                ),
                "expires_at": iso(row.expires_at),
                "click_count": int(count or 0),
                "title": row.title,
                "password_protected": row.password_hash is not None,
                "created_via": row.created_via,
                "agent_label": row.agent_label,
                "tags": tags[row.id],
                "archived_at": iso(row.archived_at),
            }
            for row, count in rows
        ]

    def get_public_by_code(self, db: Session, code: str) -> URL | None:
        """Resolve a global code for public redirects or trusted worker use.

        Args:
            db: Session requesting a shared lock until transaction end.
            code: Exact identifier without tenant filtering.

        Returns:
            A refreshed row or None. Callers must check lifecycle and access
            restrictions before disclosing any destination.
        """
        return (
            db.query(URL)
            .populate_existing()
            .filter(URL.short_code == code)
            .with_for_update(read=True)
            .first()
        )

"""Persist click deliveries and read workspace analytics.

Event ingestion resolves the tenant from stored data. Direct inserts and
reports rely on a trusted workspace supplied by the caller. Neither path
commits the session or acknowledges a broker delivery.
"""

from datetime import datetime
from datetime import timezone

from sqlalchemy import bindparam
from sqlalchemy import func
from sqlalchemy import select
from sqlalchemy import text
from sqlalchemy import Uuid
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.events.models import ClickEvent
from app.models.analytics import Analytics
from app.models.url import URL


class AnalyticsRepository:
    """Separate deduplicated worker deliveries from direct click inserts."""

    def create_event(self, db: Session, event: ClickEvent) -> None:
        """Insert a worker delivery once per non-null event ID.

        Resolve ownership from the stored code and convert the event time to
        naive UTC. A repeated ID leaves the original click unchanged.

        Args:
            db: Worker session to commit before acknowledging delivery.
            event: Parsed click with a timestamp and globally unique ID.

        Raises:
            ValueError: No stored link matches the event code.
        """
        url = db.scalar(select(URL).where(URL.short_code == event.short_code))
        if url is None:
            raise ValueError("Unknown event short code")
        db.execute(
            insert(Analytics)
            .values(
                short_code=event.short_code,
                workspace_id=url.workspace_id,
                created_by_user_id=url.created_by_user_id,
                event_id=str(event.event_id),
                clicked_at=event.occurred_at.astimezone(timezone.utc).replace(
                    tzinfo=None
                ),
            )
            .on_conflict_do_nothing(
                index_elements=[Analytics.event_id],
                index_where=text("event_id IS NOT NULL"),
            )
        )

    def create_click(
        self, db: Session, short_code: str, *, workspace_id: str
    ) -> None:
        """Append a direct click without a deduplication ID.

        Args:
            db: Session whose caller commits the click.
            short_code: Code already checked against the supplied workspace.
            workspace_id: Tenant to credit for this click.
        """
        self.batch_create_clicks(db, [short_code], workspace_id=workspace_id)

    def batch_create_clicks(
        self, db: Session, short_codes: list[str], *, workspace_id: str
    ) -> int:
        """Append each occurrence in a batch, including repeated codes.

        Args:
            db: Session holding the caller's transaction.
            short_codes: Codes already verified to belong to one tenant.
            workspace_id: Tenant recorded on every inserted row.

        Returns:
            Number submitted, or zero without executing SQL for an empty batch.
        """
        if not short_codes:
            return 0
        db.execute(
            insert(Analytics),
            [
                dict(short_code=code, workspace_id=workspace_id)
                for code in short_codes
            ],
        )
        return len(short_codes)

    def get_click_count(
        self, db: Session, short_code: str, *, workspace_id: str
    ) -> int:
        """Count stored clicks without disclosing activity in another tenant.

        Args:
            db: Reporting session.
            short_code: Exact link code.
            workspace_id: Authorized reporting scope.

        Returns:
            Zero for both an unknown code and a link with no matching clicks.
        """
        return int(
            db.scalar(
                select(func.count(Analytics.id)).where(
                    Analytics.short_code == short_code,
                    Analytics.workspace_id == workspace_id,
                )
            )
            or 0
        )

    def get_click_timestamps(
        self, db: Session, short_code: str, *, workspace_id: str
    ) -> list[datetime | str | None]:
        """Read recorded times in descending database order.

        Args:
            db: Session whose driver determines the timestamp representation.
            short_code: Link to report on.
            workspace_id: Tenant authorized to read these clicks.

        Returns:
            Driver-native timestamps, including nulls. Text queries can yield
            strings on SQLite and datetime objects on PostgreSQL.
        """
        # Preserve the established driver-native timestamp response contract.
        statement = text(
            "SELECT clicked_at FROM analytics WHERE short_code = :code "
            "AND workspace_id = :workspace_id ORDER BY clicked_at DESC"
        ).bindparams(bindparam("workspace_id", type_=Uuid(as_uuid=False)))
        return list(
            db.execute(
                statement, {"code": short_code, "workspace_id": workspace_id}
            ).scalars()
        )

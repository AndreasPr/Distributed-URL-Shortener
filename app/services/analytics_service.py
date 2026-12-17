"""Read click history for a link visible in the requested workspace.

Repositories perform the queries. Recording clicks and checking caller
permissions belong to the worker and the request layer respectively.
"""

from datetime import datetime

from sqlalchemy.orm import Session

from app.models.identity import DEFAULT_WORKSPACE_ID
from app.repositories.analytics_repository import AnalyticsRepository
from app.repositories.url_repository import URLRepository


class URLNotFoundError(LookupError):
    """The requested short code does not exist."""


class AnalyticsService:
    """Combine link lookup and analytics reads without retaining a session.

    Attributes:
        repo: Reads click timestamps and counts.
        url_repo: Checks the code in the requested tenant first.
    """

    def __init__(self) -> None:
        """Prepare repositories that share the caller’s session on each read."""
        self.repo = AnalyticsRepository()
        self.url_repo = URLRepository()

    def get_analytics(
        self,
        db: Session,
        short_code: str,
        *,
        workspace_id: str = DEFAULT_WORKSPACE_ID,
    ) -> dict[str, str | int | list[datetime | str | None]]:
        """Read recorded clicks after checking workspace ownership.

        Args:
            db: Caller-managed session. This read does not commit.
            short_code: Exact code whose history is requested.
            workspace_id: Workspace the caller may inspect.

        Returns:
            Code, click count and timestamps in descending order. The reads
            are separate, so concurrent inserts can change the count.

        Raises:
            URLNotFoundError: No matching link exists in this workspace.
        """
        if (
            self.url_repo.get_by_code(db, short_code, workspace_id=workspace_id)
            is None
        ):
            raise URLNotFoundError(short_code)
        timestamps = self.repo.get_click_timestamps(
            db, short_code, workspace_id=workspace_id
        )

        return {
            "short_code": short_code,
            "total_clicks": self.repo.get_click_count(
                db, short_code, workspace_id=workspace_id
            ),
            "timestamps": timestamps,
        }

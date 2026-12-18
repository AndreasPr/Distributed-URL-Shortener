"""Represent optional revision context for internal reports.

This richer record does not determine the fields exposed by the GitHub tool,
which returns only validated revision identifiers and context metadata.
"""

from pydantic import BaseModel


class CommitSummary(BaseModel):
    """Describe a revision associated with a reporting window.

    Attributes:
        sha: Revision identifier.
        message: Untrusted commit text.
        author: Author attribution when available.
        timestamp: Timestamp as supplied by the source.
        html_url: Optional browser location.
        files_changed: Paths supplied for this revision, empty by default.
    """

    sha: str
    message: str
    author: str | None = None
    timestamp: str
    html_url: str | None = None
    files_changed: list[str] = []

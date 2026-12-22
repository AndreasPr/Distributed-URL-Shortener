"""Validate link creation, edits and bulk input at the API boundary.

The models normalize syntax and dates without resolving DNS or reserving
codes. Bulk input retains raw rows so callers can report errors by row.
"""

from datetime import datetime
from datetime import timezone
import ipaddress
import re
from typing import Literal
from typing import Self
from urllib.parse import urlsplit
from urllib.parse import urlunsplit

from pydantic import BaseModel
from pydantic import Field
from pydantic import field_validator
from pydantic import HttpUrl
from pydantic import model_validator

RESERVED_CODES = frozenset(
    {
        "api",
        "health",
        "status",
        "auth",
        "metrics",
        "docs",
        "admin",
        "shorten",
        "urls",
        "analytics",
        "livez",
        "redoc",
        "openapi",
        "me",
        "workspaces",
        "api-keys",
        "warnings",
        "warn",
        "reports",
        "report",
        "abuse",
        "terms",
        "privacy",
        "unlock",
    }
)


class PasswordInput(BaseModel):
    """Supply a password of 6 to 128 characters and at most 512 UTF-8 bytes."""

    model_config = {"extra": "forbid"}
    password: str = Field(exclude=True, repr=False)

    @field_validator("password")
    @classmethod
    def valid_password(cls, value: str) -> str:
        """Check the password without trimming or changing its encoding.

        Args:
            value: Submitted text after string validation.

        Returns:
            The original password if both length limits hold.

        Raises:
            ValueError: The text exceeds a limit, is too short or cannot be
                encoded as UTF-8.
        """
        from app.services.link_passwords import validate_password

        return validate_password(value)


class URLCreate(BaseModel):
    """Shorten a public HTTP or HTTPS URL of up to 2048 characters.

    An optional alias is case-sensitive. Expiry must include a time zone and
    lie in the future.
    """

    password: str | None = Field(default=None, exclude=True, repr=False)

    @field_validator("password")
    @classmethod
    def valid_password(cls, value: str | None) -> str | None:
        """Allow an unprotected link or validate a supplied password.

        Args:
            value: Optional protection requested at creation.

        Returns:
            None or the original validated text.

        Raises:
            ValueError: The password fails the character or byte limits.
        """
        return (
            PasswordInput.valid_password(value) if value is not None else None
        )

    long_url: HttpUrl = Field(
        max_length=2048,
        description=(
            "Public HTTP(S) URL without credentials; maximum "
            "2048 characters."
        ),
    )
    custom_alias: str | None = Field(
        default=None,
        min_length=3,
        max_length=32,
        pattern=r"^[A-Za-z0-9_-]+$",
        description=(
            "Optional case-sensitive alias. Reserved route names are "
            "rejected case-insensitively."
        ),
    )
    expires_at: datetime | None = Field(
        default=None,
        description=(
            "Optional future ISO 8601 timestamp with "
            "timezone. Stored in UTC."
        ),
    )

    @field_validator("long_url", mode="before")
    @classmethod
    def check_raw_url(cls, value: object) -> object:
        """Reject ambiguous input before URL parsing can normalize it.

        Args:
            value: Raw destination, inspected through its string representation.

        Returns:
            The original input for further parsing by Pydantic.

        Raises:
            ValueError: The URL is too long, lacks an HTTP(S) host or contains
                credentials, ASCII control characters, spaces or backslashes.
        """
        raw = str(value)
        if len(raw) > 2048:
            raise ValueError("URL must not exceed 2048 characters")
        if re.search(r"[\x00-\x20\x7f\\]", raw):
            raise ValueError(
                (
                    "URL must not contain whitespace, control "
                    "characters, or backslashes"
                )
            )
        if not re.match(r"^https?://", raw, re.IGNORECASE):
            raise ValueError(
                "URL must use http or https and include a hostname"
            )
        if not urlsplit(raw).hostname:
            raise ValueError("URL must include a hostname")
        if "@" in urlsplit(raw).netloc:
            raise ValueError("URL credentials are not allowed")
        return value

    @field_validator("long_url")
    @classmethod
    def public_host(cls, value: HttpUrl) -> HttpUrl:
        """Normalize the authority and check literal addresses without DNS.

        Args:
            value: Parsed HTTP URL.

        Returns:
            URL with a lowercase host stripped of trailing dots, retaining
            the parsed port, path, query and fragment.

        Raises:
            ValueError: The hostname is local, malformed or scoped, or the
                literal address fails the global and multicast checks.
        """
        parsed = urlsplit(str(value))
        host = (parsed.hostname or "").lower().rstrip(".")
        if (
            not host
            or host == "localhost"
            or host.endswith((".localhost", ".local"))
        ):
            raise ValueError(
                (
                    "A public hostname is required; localhost/local "
                    "hosts are not allowed"
                )
            )
        if "%" in host:
            raise ValueError("Scoped or encoded IP addresses are not allowed")
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            if any(
                not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
                for label in host.split(".")
            ):
                raise ValueError("Invalid hostname")
        else:
            mapped = getattr(address, "ipv4_mapped", None)
            if (
                not address.is_global
                or address.is_multicast
                or (mapped is not None and not mapped.is_global)
            ):
                raise ValueError(
                    "Private, loopback, link-local, and other non-public "
                    "IP addresses are not allowed"
                )
        authority = f"[{host}]" if ":" in host else host
        if parsed.port is not None:
            authority += f":{parsed.port}"
        return HttpUrl(
            urlunsplit(
                (
                    parsed.scheme,
                    authority,
                    parsed.path,
                    parsed.query,
                    parsed.fragment,
                )
            )
        )

    @field_validator("custom_alias")
    @classmethod
    def alias_not_reserved(cls, value: str | None) -> str | None:
        """Protect route names while retaining alias case.

        Args:
            value: Requested code, absent for automatic allocation.

        Returns:
            The input without case folding.

        Raises:
            ValueError: A reserved name matches regardless of case.
        """
        if value is not None and value.lower() in RESERVED_CODES:
            raise ValueError("This alias is reserved")
        return value

    @field_validator("expires_at", mode="before")
    @classmethod
    def iso_expiry(cls, value: object) -> str | datetime | None:
        """Exclude numeric epochs before Pydantic parses timestamps.

        Args:
            value: Raw expiry input.

        Returns:
            None, a datetime or a string beginning with an ISO date and T.

        Raises:
            ValueError: The type or date prefix is unsupported.
        """
        if value is not None and not isinstance(value, (str, datetime)):
            raise ValueError("Expiry must be an ISO timestamp with timezone")
        if isinstance(value, str) and not re.match(
            r"^\d{4}-\d{2}-\d{2}[Tt]", value
        ):
            raise ValueError("Expiry must be an ISO timestamp with timezone")
        return value

    @field_validator("expires_at")
    @classmethod
    def future_expiry(cls, value: datetime | None) -> datetime | None:
        """Compare an explicit instant with the current UTC clock.

        Args:
            value: Parsed expiry, or None for no deadline.

        Returns:
            An aware UTC timestamp or None.

        Raises:
            ValueError: The offset is missing or the deadline is not future.
        """
        if value is None:
            return None
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Expiry must include a timezone")
        value = value.astimezone(timezone.utc)
        if value <= datetime.now(timezone.utc):
            raise ValueError("Expiry must be in the future")
        return value


class URLResponse(BaseModel):
    """Return the short code and, when available, its origin and agent label."""

    created_via: Literal["human", "api", "agent"] | None = None
    agent_label: str | None = None
    short_code: str


def normalize_tag(value: str) -> str:
    """Produce a stable tag for exact matching.

    Args:
        value: Label before whitespace trimming and lowercasing.

    Returns:
        A normalized label starting with an ASCII letter or digit.

    Raises:
        ValueError: Length falls outside 1 to 32 or a character other than
            a letter, digit, underscore or hyphen remains.
    """
    value = value.strip().lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,31}", value):
        raise ValueError(
            (
                "Tags must be 1–32 lowercase letters, digits, "
                "hyphens or underscores"
            )
        )
    return value


class URLPatch(BaseModel):
    """Change at least one link field without replacing the destination.

    Titles may contain up to 120 characters. A link accepts up to 10 distinct
    tags.
    """

    password: str | None = Field(default=None, exclude=True, repr=False)

    @field_validator("password")
    @classmethod
    def valid_password(cls, value: str | None) -> str | None:
        """Accept removal or apply the creation limits to a replacement.

        Args:
            value: New password or an explicit null.

        Returns:
            Validated text or None. Field presence distinguishes a null from
            an omitted edit.

        Raises:
            ValueError: The replacement does not meet password requirements.
        """
        return URLCreate.valid_password(value)

    model_config = {"extra": "forbid"}
    title: str | None = None
    tags: list[str] = Field(default_factory=list)
    archived: bool = False
    expires_at: datetime | None = None

    @field_validator("title")
    @classmethod
    def valid_title(cls, value: str | None) -> str | None:
        """Trim a display title and treat blank text as a cleared title.

        Args:
            value: Optional text before trimming.

        Returns:
            A nonempty title or None.

        Raises:
            ValueError: Input contains control characters or the trimmed title
                exceeds 120 characters.
        """
        if value is None:
            return None
        if any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in value):
            raise ValueError("Title must not contain control characters")
        value = value.strip()
        if len(value) > 120:
            raise ValueError("Title must not exceed 120 characters")
        return value or None

    @field_validator("tags")
    @classmethod
    def valid_tags(cls, values: list[str]) -> list[str]:
        """Count distinct labels only after normalization.

        Args:
            values: Proposed replacements, possibly duplicated.

        Returns:
            Sorted unique tags, including an empty list to clear tags.

        Raises:
            ValueError: A tag is invalid or more than ten distinct tags remain.
        """
        tags = sorted({normalize_tag(tag) for tag in values})
        if len(tags) > 10:
            raise ValueError("At most 10 tags per link")
        return tags

    @field_validator("expires_at", mode="before")
    @classmethod
    def iso_expiry(cls, value: object) -> str | datetime | None:
        """Apply the creation timestamp syntax check before parsing an edit."""
        return URLCreate.iso_expiry(value)

    @field_validator("expires_at")
    @classmethod
    def future_expiry(cls, value: datetime | None) -> datetime | None:
        """Normalize an edited deadline to future UTC or accept its removal."""
        return URLCreate.future_expiry(value)

    @model_validator(mode="after")
    def nonempty(self) -> Self:
        """Distinguish an explicit reset from an empty update.

        Returns:
            The validated edit, including fields explicitly set to defaults.

        Raises:
            ValueError: No editable field was supplied.
        """
        if not self.model_fields_set:
            raise ValueError("Send at least one editable field")
        return self


class BulkRow(URLCreate):
    """Validate one imported link using creation and editing constraints.

    Unknown fields are rejected. A dictionary cannot include a password
    key even when its value is null.

    Attributes:
        custom_alias: Optional code supplied under the input name alias.
        title: Optional trimmed label with the same limit as an edit.
        tags: Sorted distinct labels, empty by default.
    """

    @model_validator(mode="before")
    @classmethod
    def no_password(cls, value: object) -> object:
        """Reject password columns before inherited field validation.

        Args:
            value: Unparsed row.

        Returns:
            Input for the remaining field checks.

        Raises:
            ValueError: A dictionary contains the password key.
        """
        if isinstance(value, dict) and "password" in value:
            raise ValueError("Bulk rows do not accept passwords")
        return value

    model_config = {"extra": "forbid"}
    custom_alias: str | None = Field(
        default=None,
        alias="alias",
        min_length=3,
        max_length=32,
        pattern=r"^[A-Za-z0-9_-]+$",
    )
    title: str | None = None
    tags: list[str] = Field(default_factory=list)

    @field_validator("title")
    @classmethod
    def valid_title(cls, value: str | None) -> str | None:
        """Apply the dashboard title rules to an imported label."""
        return URLPatch.valid_title(value)

    @field_validator("tags")
    @classmethod
    def valid_tags(cls, value: list[str]) -> list[str]:
        """Deduplicate and sort imported tags under the per-link limit."""
        return URLPatch.valid_tags(value)


class BulkRequest(BaseModel):
    """Submit a nonempty list of link records within the import size limit.

    Each record is validated separately.
    """

    model_config = {"extra": "forbid"}
    # Raw rows let the service collect safe errors for every row, never
    # Pydantic inputs.
    rows: list[dict[str, object]]

    @field_validator("rows", mode="before")
    @classmethod
    def bounded_rows(cls, value: object) -> list[object]:
        """Check batch size before parsing individual row dictionaries.

        Args:
            value: Unparsed rows field.

        Returns:
            Original list in submission order for row-level error reporting.

        Raises:
            ValueError: Input is not a list or its size exceeds the permitted
                range, including an empty batch.
        """
        from app.services.entitlements import enforce_bulk_rows
        from app.services.entitlements import plans

        if not isinstance(value, list):
            raise ValueError("Invalid bulk row count")
        enforce_bulk_rows(
            len(value), max(plans().values(), key=lambda p: p.bulk_rows)
        )
        return value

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
    model_config = {"extra": "forbid"}
    password: str = Field(exclude=True, repr=False)

    @field_validator("password")
    @classmethod
    def valid_password(cls, value):
        from app.services.link_passwords import validate_password

        return validate_password(value)


class URLCreate(BaseModel):
    password: str | None = Field(default=None, exclude=True, repr=False)

    @field_validator("password")
    @classmethod
    def valid_password(cls, value):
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
    def check_raw_url(cls, value):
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
        if value is not None and value.lower() in RESERVED_CODES:
            raise ValueError("This alias is reserved")
        return value

    @field_validator("expires_at", mode="before")
    @classmethod
    def iso_expiry(cls, value):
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
        if value is None:
            return None
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Expiry must include a timezone")
        value = value.astimezone(timezone.utc)
        if value <= datetime.now(timezone.utc):
            raise ValueError("Expiry must be in the future")
        return value


class URLResponse(BaseModel):
    created_via: Literal["human", "api", "agent"] | None = None
    agent_label: str | None = None
    short_code: str


def normalize_tag(value: str) -> str:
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
    password: str | None = Field(default=None, exclude=True, repr=False)

    @field_validator("password")
    @classmethod
    def valid_password(cls, value):
        return URLCreate.valid_password(value)

    model_config = {"extra": "forbid"}
    title: str | None = None
    tags: list[str] = Field(default_factory=list)
    archived: bool = False
    expires_at: datetime | None = None

    @field_validator("title")
    @classmethod
    def valid_title(cls, value: str | None) -> str | None:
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
        tags = sorted({normalize_tag(tag) for tag in values})
        if len(tags) > 10:
            raise ValueError("At most 10 tags per link")
        return tags

    @field_validator("expires_at", mode="before")
    @classmethod
    def iso_expiry(cls, value):
        return URLCreate.iso_expiry(value)

    @field_validator("expires_at")
    @classmethod
    def future_expiry(cls, value):
        return URLCreate.future_expiry(value)

    @model_validator(mode="after")
    def nonempty(self):
        if not self.model_fields_set:
            raise ValueError("Send at least one editable field")
        return self


class BulkRow(URLCreate):
    """Shared creation and metadata validators; alias is the CSV/API name."""

    @model_validator(mode="before")
    @classmethod
    def no_password(cls, value):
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
    def valid_title(cls, value):
        return URLPatch.valid_title(value)

    @field_validator("tags")
    @classmethod
    def valid_tags(cls, value):
        return URLPatch.valid_tags(value)


class BulkRequest(BaseModel):
    model_config = {"extra": "forbid"}
    # Raw rows let the service collect safe errors for every row, never
    # Pydantic inputs.
    rows: list[dict[str, object]]

    @field_validator("rows", mode="before")
    @classmethod
    def bounded_rows(cls, value):
        from app.services.entitlements import enforce_bulk_rows

        if not isinstance(value, list):
            raise ValueError("Invalid bulk row count")
        enforce_bulk_rows(len(value))
        return value

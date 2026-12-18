"""Read MCP settings from the process environment at import time.

The package does not implicitly open local configuration files. Dispatch
checks opt-ins and the upstream API enforces its own authorization.
"""

import re
import unicodedata

from pydantic import Field
from pydantic import field_validator
from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict


class MCPSettings(BaseSettings):
    """Hold source configuration and explicit permission switches.

    Treat the shared instance as read-only during concurrent calls. Enabling
    a write locally cannot grant access at the remote service.

    Attributes:
        MCP_API_BASE_URL: Origin checked before project requests.
        MCP_API_KEY: Credential used only for project API calls.
        MCP_ALLOW_WRITE: Global gate for write tools.
        MCP_AGENT_LABEL: Optional normalized attribution text.
        MCP_HTTP_TIMEOUT_SECONDS: Project and notification HTTP timeout.
        MCP_GITHUB_ENABLED: Permit optional commit reads.
        MCP_SLACK_POST_ENABLED: Additional permission for explicit
            notifications.
        GITHUB_TOKEN: Optional credential for commit requests.
        GITHUB_REPOSITORY: Configured repository selector.
        SLACK_WEBHOOK_URL: Notification destination checked before use.
        MCP_ABUSE_WINDOW_MINUTES: Configured window distinct from the tool
            input default.
        MCP_GITHUB_TIMEOUT_SECONDS: Commit request timeout in seconds.
        ABNORMAL_VELOCITY_MULTIPLIER: Relative velocity comparison factor.
        ABNORMAL_VELOCITY_MIN_CLICKS: Minimum activity for velocity assessment.
        RATE_LIMIT_TRIGGER_THRESHOLD: Rejection criterion for flagging.
        SUSPECTED_BOT_PATTERN_THRESHOLD: Configured value unused by the current
            assessment.
    """

    model_config = SettingsConfigDict(extra="ignore")
    MCP_API_BASE_URL: str = "http://localhost:8000"
    MCP_API_KEY: str = ""
    MCP_ALLOW_WRITE: bool = False
    MCP_AGENT_LABEL: str | None = None
    MCP_HTTP_TIMEOUT_SECONDS: float = Field(default=10, gt=0, le=60)
    MCP_GITHUB_ENABLED: bool = False
    MCP_SLACK_POST_ENABLED: bool = False
    GITHUB_TOKEN: str | None = None
    GITHUB_REPOSITORY: str | None = None
    SLACK_WEBHOOK_URL: str | None = None
    MCP_ABUSE_WINDOW_MINUTES: int = Field(default=60, ge=1, le=60)
    MCP_GITHUB_TIMEOUT_SECONDS: int = 10
    ABNORMAL_VELOCITY_MULTIPLIER: float = 3.0
    ABNORMAL_VELOCITY_MIN_CLICKS: int = 10
    RATE_LIMIT_TRIGGER_THRESHOLD: int = 5
    SUSPECTED_BOT_PATTERN_THRESHOLD: int = 10

    @field_validator("MCP_AGENT_LABEL", mode="before")
    @classmethod
    def safe_agent_label(cls, value: object) -> str | None:
        """Discard invalid attribution without rejecting configuration.

        Args:
            value: Unparsed optional label from the settings source.

        Returns:
            Normalized, trimmed text within the allowed alphabet and length or
            None for unsupported input.
        """
        if not isinstance(value, str) or len(value) > 256:
            return None
        if any(unicodedata.category(char).startswith("C") for char in value):
            return None
        value = unicodedata.normalize("NFC", value).strip()
        return (
            value if re.fullmatch(r"[A-Za-z0-9 ._:/-]{1,40}", value) else None
        )

    @field_validator("MCP_ALLOW_WRITE", mode="before")
    @classmethod
    def explicit_write_opt_in(cls, value: object) -> bool:
        """Require an unambiguous write permission value.

        Args:
            value: Boolean or case-insensitive true or false string.

        Returns:
            The explicitly selected permission.

        Raises:
            ValueError: The supplied value uses another representation.
        """
        if isinstance(value, bool):
            return value
        if isinstance(value, str) and value.lower() in {"true", "false"}:
            return value.lower() == "true"
        raise ValueError("MCP_ALLOW_WRITE must be true or false")


settings = MCPSettings()

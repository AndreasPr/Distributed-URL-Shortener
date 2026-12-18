"""Describe the creation channel recorded alongside a link.

The caller supplies an authenticated principal. Client labels are display
metadata and cannot confer permissions or change plan accounting.
"""

from collections.abc import Mapping
from dataclasses import dataclass
import re
import unicodedata

from app.api.principal import Principal


@dataclass(frozen=True)
class Attribution:
    """Carry an immutable origin through link creation and serialization.

    Attributes:
        created_via: Human, API, agent or anonymous origin, or None if unknown.
        agent_label: Optional self-reported display name for agent traffic.
    """

    created_via: str | None = None
    agent_label: str | None = None

    def fields(self) -> dict[str, str | None]:
        """Return both storage fields, preserving unknown values as nulls."""
        return {
            "created_via": self.created_via,
            "agent_label": self.agent_label,
        }


def sanitize_agent_label(value: str | None) -> str | None:
    """Normalize a display label without hiding control characters.

    Args:
        value: Optional client-supplied name.

    Returns:
        Trimmed NFC text of up to 40 permitted ASCII characters, or None
        for invalid, empty or oversized input.
    """
    if not isinstance(value, str) or len(value) > 256:
        return None
    # Do not trim away control characters and accidentally accept their payload.
    if any(unicodedata.category(char).startswith("C") for char in value):
        return None
    value = unicodedata.normalize("NFC", value).strip()
    return value if re.fullmatch(r"[A-Za-z0-9 ._:/-]{1,40}", value) else None


def creation_attribution(
    principal: Principal, headers: Mapping[str, str] | None = None
) -> Attribution:
    """Classify a creation request without treating a client hint as proof.

    Args:
        principal: Authenticated user or API credential.
        headers: Optional mapping supporting lowercase header lookup.

    Returns:
        Human for any user session. Only the exact MCP marker on a key
        request selects agent attribution. Other key requests record API.
    """
    if principal.auth_method == "user":
        return Attribution("human")
    if headers is not None and headers.get("x-relaymark-client") == "mcp":
        return Attribution(
            "agent",
            sanitize_agent_label(headers.get("x-relaymark-agent-label")),
        )
    return Attribution("api")

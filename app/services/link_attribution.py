"""Informational creation channel; never authorization, billing or\
 abuse policy."""

from collections.abc import Mapping
from dataclasses import dataclass
import re
import unicodedata

from app.api.principal import Principal


@dataclass(frozen=True)
class Attribution:
    created_via: str | None = None
    agent_label: str | None = None

    def fields(self) -> dict[str, str | None]:
        return {
            "created_via": self.created_via,
            "agent_label": self.agent_label,
        }


def sanitize_agent_label(value: str | None) -> str | None:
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
    if principal.auth_method == "user":
        return Attribution("human")
    if headers is not None and headers.get("x-relaymark-client") == "mcp":
        return Attribution(
            "agent",
            sanitize_agent_label(headers.get("x-relaymark-agent-label")),
        )
    return Attribution("api")

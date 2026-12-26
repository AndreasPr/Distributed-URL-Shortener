"""Export public limits and USD offers for the frontend."""

import json
from pathlib import Path
from unittest.mock import patch

from app.core.config import settings
from app.services import entitlements
from app.services.billing.console import _catalog


def generate() -> str:
    """Serialize public fields only, preserving the disabled catalog."""
    with patch.object(settings, "BILLING_ENABLED", False):
        result = entitlements.catalog()
    with patch.object(settings, "BILLING_ENABLED", True):
        result["paid"] = [plan.model_dump() for plan in _catalog()]
    return json.dumps(result, indent=2) + "\n"


if __name__ == "__main__":
    Path("frontend/lib/plan-catalog.json").write_text(generate())

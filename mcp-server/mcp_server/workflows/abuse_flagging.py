"""Interpret completed activity measurements on demand.

This workflow compares supplied values only. It neither fetches missing
observations nor starts review or notification actions.
"""

from typing import Any

from mcp_server.config import settings


# Signal and assessment JSON mix numeric fields and nested source states.
def assess(signals: dict[str, Any]) -> dict[str, Any]:
    """Classify one activity window while preserving source uncertainty.

    Args:
        signals: Projected activity fields. Successful sources must supply
            numeric observations for the comparisons they reach.

    Returns:
        An unknown decision when any source did not succeed, otherwise a
        heuristic flag with reasons. The result shares its input and source
        state mappings with the caller.

    Raises:
        KeyError: A required field is absent.
        TypeError: A comparison encounters a missing or nonnumeric value
            despite successful source states.
    """
    states = signals["sources_status"]
    if any(state != "ok" for state in states.values()):
        return {
            "short_code": signals["short_code"],
            "flagged": None,
            "reason": "incomplete_sources",
            "signals": signals,
            "sources_status": states,
        }
    reasons = []
    count = signals["click_count"]
    velocity = signals["click_velocity"]
    baseline = signals["rolling_average_velocity"]
    if count >= settings.ABNORMAL_VELOCITY_MIN_CLICKS and (
        baseline == 0
        or velocity > baseline * settings.ABNORMAL_VELOCITY_MULTIPLIER
    ):
        reasons.append("click_velocity")
    if (
        signals["rate_limit_rejections"]
        >= settings.RATE_LIMIT_TRIGGER_THRESHOLD
    ):
        reasons.append("rate_limit_rejections")
    return {
        "short_code": signals["short_code"],
        "flagged": bool(reasons),
        "reasons": reasons,
        "heuristic": True,
        "signals": signals,
        "sources_status": states,
    }

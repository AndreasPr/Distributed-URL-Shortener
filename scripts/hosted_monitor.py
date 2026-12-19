#!/usr/bin/env python3
"""Check hosted dependencies or raise quota issues from measured usage.

Scheduled health reads use API_ORIGIN. Quota mode also requires
USAGE_API_KEY, GITHUB_REPOSITORY and GH_TOKEN. It can create or escalate
issues but cannot upgrade plans. Both modes reject non-HTTPS API origins.
"""

import argparse
from collections.abc import Callable
import json
import math
import os
import re
from typing import Any
import urllib.error
from urllib.parse import urlsplit
import urllib.request


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Prevent monitoring credentials from following HTTP redirects."""

    def redirect_request(
        self,
        req: object,
        fp: object,
        code: int,
        msg: str,
        headers: object,
        newurl: str,
    ) -> None:
        """Keep the original HTTP status visible to the caller."""
        return None


# Health, quota and issue endpoints return different JSON structures.
def request(
    url: str,
    token: str | None = None,
    payload: dict[str, str] | None = None,
    method: str | None = None,
    api_key: bool = False,
) -> Any:
    """Read a bounded JSON response without following redirects.

    Args:
        url: Destination chosen by the monitor.
        token: Optional credential for this request.
        payload: Issue fields to send as JSON when writing.
        method: Optional explicit HTTP verb.
        api_key: Select the project credential header instead of bearer auth.

    Returns:
        Decoded JSON within the one-megabyte read limit.

    Raises:
        ValueError: Body too large or invalid JSON.
        OSError: Transport, HTTP status or timeout failure.
    """
    headers = {"Accept": "application/json", "User-Agent": "relaymark-monitor"}
    if token:
        headers["X-API-Key" if api_key else "Authorization"] = (
            token if api_key else "Bearer " + token
        )
    data = json.dumps(payload).encode() if payload is not None else None
    if data:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.build_opener(NoRedirect()).open(
        req, timeout=90
    ) as response:
        body = response.read(1024 * 1024 + 1)
        if len(body) > 1024 * 1024:
            raise ValueError("Response too large")
        return json.loads(body)


def origin(value: str) -> str:
    """Validate the configured API location before appending monitor paths.

    Args:
        value: Candidate HTTPS origin without credentials or query text.

    Returns:
        Validated origin with the trailing slash removed.

    Raises:
        ValueError: Invalid scheme, host or additional URL components.
    """
    parsed = urlsplit(value)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or parsed.path not in {"", "/"}
    ):
        raise ValueError("HTTPS API origin required")
    return value.rstrip("/")


# The measured limits have provider-specific JSON metadata.
def breaches(
    snapshot: dict[str, Any],
) -> list[tuple[str, int, float, float, bool]]:
    """Select the highest alert level reached for each measured quota.

    Args:
        snapshot: Usage JSON containing named limits and measurement states.

    Returns:
        Name, warning percentage, consumption, capacity and estimate flag per
        breach. Uncapped measurements do not generate findings.

    Raises:
        ValueError: A name, measurement or numeric limit is invalid.
        KeyError: Required snapshot fields are absent.
    """
    result = []
    for entry in snapshot["limits"]:
        name, limit, used = entry["name"], entry.get("limit"), entry.get("used")
        if not re.fullmatch(r"[a-z_]{1,50}", name):
            raise ValueError("Invalid limit name")
        if entry.get("status") != "ok" or used is None:
            raise ValueError("Usage measurement unavailable")
        if limit is None:
            continue
        if (
            not all(
                isinstance(v, (int, float)) and math.isfinite(v)
                for v in (limit, used)
            )
            or limit <= 0
            or used < 0
        ):
            raise ValueError("Invalid usage values")
        ratio = used / limit
        if ratio >= 0.7:
            result.append(
                (
                    name,
                    90 if ratio >= 0.9 else 70,
                    used,
                    limit,
                    bool(entry.get("estimated")),
                )
            )
    return result


# The injected transport handles issue lists and individual issue JSON.
def update_issues(
    snapshot: dict[str, Any],
    repository: str,
    token: str,
    call: Callable[..., Any] = request,
) -> None:
    """Create or escalate bot-owned issues for current breaches.

    Search open issues within a fixed page budget. Existing severe alerts
    are never downgraded or closed here. Concurrent runs can race.

    Args:
        snapshot: API usage data to validate before any issue writes.
        repository: Owner and project selector.
        token: Credential for issue reads and writes.
        call: Synchronous transport for paginated reads and mutations.

    Raises:
        ValueError: Invalid target, incomplete measurements or exhausted page
            budget.
        OSError: An issue request failed, possibly after earlier writes.
    """
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
        raise ValueError("Invalid repository")
    base = "https://api.github.com/repos/" + repository + "/issues"
    findings = breaches(snapshot)
    if not findings:
        return
    existing = []
    for page in range(1, 11):
        batch = call(base + f"?state=open&per_page=100&page={page}", token)
        existing.extend(batch)
        if len(batch) < 100:
            break
    else:
        raise ValueError("Issue pagination budget exceeded")
    for name, level, used, limit, estimated in findings:
        marker = f"<!-- relaymark-quota:{name} -->"
        title = f"Quota {level}%: {name}"
        previous = next(
            (
                i
                for i in existing
                if not i.get("pull_request")
                and marker in (i.get("body") or "")
                and i.get("user", {}).get("login") == "github-actions[bot]"
            ),
            None,
        )
        if previous and (
            previous["title"] == title
            or previous["title"].startswith("Quota 90%:")
        ):
            continue
        payload = {
            "title": title,
            "body": (
                f"{marker}\nMeasured usage: {used:g} / "
                f"{limit:g}.\nEstimated: {estimated}.\nReview "
                f"docs/hosted-limits.md; reduce usage or disable "
                f"writes. No automatic paid upgrade.\nOnly "
                f"API-measured limits are covered; provider billing "
                f"dashboards require separate review."
            ),
        }
        if previous:
            call(
                base + "/" + str(int(previous["number"])),
                token,
                payload,
                "PATCH",
            )
        else:
            call(base, token, payload, "POST")


def main() -> None:
    """Run the health or quota job with bounded failure diagnostics.

    Return normally on success. Do not print response bodies.

    Raises:
        SystemExit: Exit 1 for a failed check or 2 for invalid arguments.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["health", "quota"])
    args = parser.parse_args()
    try:
        base = origin(os.environ["API_ORIGIN"])
        if args.mode == "health":
            body = request(base + "/health")
            if (
                body.get("status") != "ok"
                or body.get("db") != "reachable"
                or body.get("redis") != "reachable"
            ):
                raise ValueError("Dependency degraded")
            print("PASS: health, database and Redis reachable")
        else:
            snapshot = request(
                base + "/admin/usage", os.environ["USAGE_API_KEY"], api_key=True
            )
            update_issues(
                snapshot,
                os.environ["GITHUB_REPOSITORY"],
                os.environ["GH_TOKEN"],
            )
            print(
                (
                    "PASS: measured quota checks completed; billing "
                    "dashboards remain manual"
                )
            )
    except Exception as exc:
        # Keep monitor credentials out of scheduled job output.
        print(
            "FAIL: monitor ("
            + type(exc).__name__
            + "); inspect configuration/dependencies privately"
        )
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()

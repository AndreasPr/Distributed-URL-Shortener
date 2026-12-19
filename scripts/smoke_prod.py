"""Verify a deployment with one temporary link and real click events.

CI requires API_ORIGIN and SMOKE_API_KEY. Optional SMOKE_SHORT_BASE_URL adds
a redirect hop to check and SMOKE_EXPECTED_REVISION gates readiness. The
script rejects unsafe bases and attempts deletion after creation. Analytics
and quota effects may remain.
"""

from collections.abc import Callable
from datetime import datetime
from datetime import timedelta
from datetime import timezone
import os
import re
import sys
import time
from typing import Any
from urllib.parse import urlsplit
from uuid import uuid4

import requests


class Failure(Exception):
    """Represent an operational failure suitable for a short CI diagnostic."""

    pass


def base(value: str) -> str:
    """Require HTTPS without credentials, query parameters or fragments.

    Args:
        value: API origin or short-link base, possibly with a path.

    Returns:
        Validated address without trailing slashes.

    Raises:
        Failure: The address violates the transport requirements.
        ValueError: The URL parser rejected malformed syntax.
    """
    parsed = urlsplit(value)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
    ):
        raise Failure("configuration: use credential-free HTTPS origins/bases")
    return value.rstrip("/")


# Forward endpoint-specific request options to the HTTP client.
def request(
    session: requests.Session,
    method: str,
    url: str,
    *,
    key: str | None = None,
    timeout: float = 10,
    **kwargs: Any,
) -> requests.Response:
    """Issue one smoke request without following redirect responses.

    Args:
        session: HTTP client owned by the smoke run.
        method: Requested HTTP verb.
        url: Endpoint assembled from the checked deployment base.
        key: Optional credential for protected API operations.
        timeout: Request timeout in seconds.
        **kwargs: Additional client options such as the creation payload.

    Returns:
        Original response with status and redirect headers intact.

    Raises:
        Failure: The client reported a network or request error.
    """
    headers = {"X-API-Key": key} if key else {}
    try:
        return session.request(
            method,
            url,
            headers=headers,
            timeout=timeout,
            allow_redirects=False,
            **kwargs,
        )
    except requests.RequestException:
        raise Failure("network: request failed or timed out") from None


def wait_live(
    session: requests.Session,
    api: str,
    seconds: float,
    revision: str = "",
    clock: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
) -> None:
    """Poll liveness until the requested deployment responds.

    Args:
        session: Shared client for bounded probes.
        api: Validated API origin.
        seconds: Overall polling budget in seconds.
        revision: Optional deployment identifier required in the response.
        clock: Monotonic seconds source.
        sleep: Delay function receiving seconds.

    Raises:
        Failure: No qualifying HTTP 200 response arrived in time.
    """
    deadline = clock() + seconds
    while clock() < deadline:
        try:
            response = request(
                session,
                "GET",
                api + "/livez",
                timeout=max(0.1, min(5, deadline - clock())),
            )
            if response.status_code == 200 and (
                not revision
                or response.headers.get("X-Deployment-Revision") == revision
            ):
                return
        except Failure:
            pass
        sleep(min(2, max(0, deadline - clock())))
    raise Failure(
        "deployment: expected revision not live"
        if revision
        else "cold start: /livez did not return 200 within 90 seconds"
    )


def smoke(
    session: requests.Session,
    api: str,
    short_base: str,
    key: str,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> None:
    """Exercise readiness, creation, redirect and asynchronous analytics.

    Use a fresh alias and request one redirect per distinct base. Expect the
    corresponding click count, then attempt deletion even on failure.
    Preserve the earlier failure when cleanup also fails.

    Args:
        session: HTTP client for all probes.
        api: API origin without a path.
        short_base: Public link base to check in addition to the API.
        key: Synthetic credential with read and write access.
        sleep: Delay between readiness or analytics checks in seconds.
        clock: Monotonic time source in seconds.

    Raises:
        Failure: A probe, contract check or cleanup failed.
    """
    wait_live(session, api, 90, clock=clock, sleep=sleep)
    # /livez intentionally answers before migrations and consumers are ready.
    ready_until = clock() + 60
    while True:
        health = request(session, "GET", api + "/health")
        if health.status_code == 200:
            break
        if clock() >= ready_until:
            raise Failure(
                (
                    f"health: HTTP {health.status_code}; inspect Render "
                    f"dependency health"
                )
            )
        sleep(2)
    code = "smoke-" + uuid4().hex[:16]
    destination = "https://example.com/"
    problem = None
    try:
        result = request(
            session,
            "POST",
            api + "/shorten",
            key=key,
            json={
                "long_url": destination,
                "custom_alias": code,
                "expires_at": (
                    datetime.now(timezone.utc) + timedelta(hours=1)
                ).isoformat(),
            },
        )
        if result.status_code != 200:
            raise Failure(
                (
                    f"creation: HTTP {result.status_code}; check key "
                    f"owner/scopes/quota"
                )
            )
        if result.json().get("short_code") != code:
            raise Failure("creation: unexpected response contract")
        bases = list(dict.fromkeys([api, short_base]))
        for index, origin in enumerate(bases):
            redirect = request(session, "GET", origin + "/" + code)
            if (
                redirect.status_code != 307
                or redirect.headers.get("Location") != destination
            ):
                raise Failure(
                    (
                        f"redirect hop {index + 1}: wrong 307/Location; try "
                        f"API directly"
                    )
                )
        deadline = clock() + 60
        while clock() < deadline:
            analytics = request(
                session, "GET", api + "/analytics/" + code, key=key
            )
            if analytics.status_code != 200:
                raise Failure(
                    f"analytics: HTTP {analytics.status_code}; check read scope"
                )
            count = analytics.json().get("total_clicks")
            if count == len(bases):
                break
            if isinstance(count, int) and count > len(bases):
                raise Failure("analytics: duplicate/unexpected clicks")
            sleep(2)
        else:
            raise Failure(
                (
                    "analytics: clicks not visible within 60 seconds; "
                    "inspect worker/broker"
                )
            )
    except Exception as exc:
        # Preserve cleanup and redact malformed upstream responses.
        problem = (
            exc
            if isinstance(exc, Failure)
            else Failure("response: invalid API contract")
        )
    finally:
        try:
            removed = request(session, "DELETE", api + "/urls/" + code, key=key)
            if removed.status_code not in (204, 404):
                raise Failure(
                    (
                        f"cleanup: HTTP {removed.status_code}; inspect "
                        f"synthetic links"
                    )
                )
        except Failure as exc:
            problem = problem or exc
    if problem:
        raise problem
    print(
        (
            "PASS: livez, health, exact 307/Location, "
            "analytics and synthetic-link cleanup"
        )
    )


def main() -> int:
    """Check configuration and optionally wait for the release revision.

    Returns:
        Exit code 0 after successful checks and cleanup, otherwise 1 with a
        diagnostic that omits private details.
    """
    try:
        api = base(os.environ.get("API_ORIGIN", ""))
        if urlsplit(api).path:
            raise Failure(
                "configuration: API_ORIGIN must be an origin without a path"
            )
        short = base(os.environ.get("SMOKE_SHORT_BASE_URL") or api)
        key = os.environ.get("SMOKE_API_KEY", "")
        if not key:
            raise Failure("configuration: synthetic read/write key is missing")
        with requests.Session() as session:
            session.trust_env = False
            revision = os.environ.get("SMOKE_EXPECTED_REVISION", "")
            if revision:
                if not re.fullmatch(r"[0-9a-f]{40}", revision):
                    raise Failure(
                        "configuration: expected revision must be a commit SHA"
                    )
                # Build/deploy wait is separate from the 90-second
                # cold-start check.
                wait_live(session, api, 900, revision)
            smoke(session, api, short, key)
        return 0
    except Failure as exc:
        print("FAIL: " + str(exc))
        return 1
    except Exception:
        # Keep unexpected verification details out of CI logs.
        print(
            (
                "FAIL: unexpected configuration/verification "
                "error; details withheld"
            )
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())

"""Measure redirects and click delivery during a local service outage.

Operators need a read/write API_KEY and an isolated running stack. Only the API
receives the key. Both HTTP origins default to loopback. CHAOS_BACKEND
and EVENT_BUS select services to disrupt. Only worker faults with an
explicit kind KUBE_CONTEXT are allowed on Kubernetes. Runs leave a link and
a JSON report in chaos/results.
"""

from datetime import datetime
from datetime import timezone
import ipaddress
import json
import math
import os
from pathlib import Path
import re
import signal
import socket
import subprocess
import sys
import threading
import time
from types import FrameType
from typing import Any
from urllib.error import HTTPError
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import build_opener
from urllib.request import HTTPRedirectHandler
from urllib.request import ProxyHandler
from urllib.request import Request

DEFAULT_API = "http://127.0.0.1:8000"


def _origin(value: str) -> str:
    """Accept only a credential-free HTTP origin that is safe to display."""
    parsed = urlsplit(value)
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.hostname
        or parsed.port == 0
        or parsed.path not in {"", "/"}
        or not re.fullmatch(r"[a-zA-Z0-9.\[\]:_-]+", parsed.netloc)
        or value.rstrip("/") != f"{parsed.scheme}://{parsed.netloc}"
    ):
        raise ValueError("Invalid HTTP origin")
    return f"{parsed.scheme}://{parsed.netloc}"


def _check_addresses(origin: str, allow_remote: bool = False) -> None:
    """Reject empty DNS answers or even one non-loopback address by default."""
    host = urlsplit(origin).hostname
    if not host:
        raise ValueError("Missing host")
    answers = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    if not answers or (
        not allow_remote
        and not all(
            ipaddress.ip_address(answer[4][0]).is_loopback for answer in answers
        )
    ):
        raise ValueError("Loopback required")


def _check_origins(allow_remote: bool) -> None:
    """Warn before DNS or control commands, excluding credentials and paths."""
    api = _origin(os.environ.get("BASE_URL", DEFAULT_API))
    metrics = _origin(os.environ.get("METRICS_BASE_URL", api))
    if allow_remote:
        print(
            f"WARNING: remote HTTP allowed. API={api} metrics={metrics}",
            file=sys.stderr,
            flush=True,
        )
    _check_addresses(api, allow_remote)
    _check_addresses(metrics, allow_remote)


def _local_docker(endpoint: str) -> bool:
    """Accept absolute Unix sockets and local Windows named pipes only."""
    return bool(
        re.fullmatch(r"unix:///[^/\s].*|npipe:////[.]/pipe/[^/\s]+", endpoint)
    )


def _check_control(controller: "Controller") -> None:
    """Validate the selected control plane before any service operation."""
    if controller.backend == "kind":
        server = controller.command(
            [
                "config",
                "view",
                "--minify",
                "-o",
                "jsonpath={.clusters[0].cluster.server}",
            ]
        ).strip()
        _check_addresses(_origin(server))
        return
    override = os.environ.get("DOCKER_HOST")
    if override and not _local_docker(override):
        raise ValueError("Remote Docker override")
    endpoint = subprocess.check_output(
        [
            "docker",
            "context",
            "inspect",
            "--format",
            "{{.Endpoints.docker.Host}}",
        ],
        timeout=10,
        stderr=subprocess.PIPE,
        text=True,
    ).strip()
    if not _local_docker(endpoint):
        raise ValueError("Remote Docker context")


class NoRedirect(HTTPRedirectHandler):
    """Expose the first response so probes cannot visit the destination."""

    def redirect_request(
        self,
        req: object,
        fp: object,
        code: int,
        msg: str,
        headers: object,
        newurl: str,
    ) -> None:
        """Decline the follow-up request for every redirect status."""
        return None


def http(
    path: str,
    method: str = "GET",
    body: dict[str, str] | None = None,
    base_url: str | None = None,
) -> tuple[int, str]:
    """Probe an API or metrics path without following redirects.

    Args:
        path: Path appended to the selected origin.
        method: HTTP verb for the probe.
        body: Optional fields to encode as JSON.
        base_url: Unauthenticated metrics origin override.

    Returns:
        Status and decoded body, or zero and empty text on transport failure.
    """
    api = _origin(os.environ.get("BASE_URL", DEFAULT_API))
    origin = api if base_url is None else _origin(base_url)
    headers = {}
    if origin == api and path != "/metrics" and base_url is None:
        headers["X-API-Key"] = os.environ["API_KEY"]
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode()
    req = Request(
        origin + path,
        data=data,
        headers=headers,
        method=method,
    )
    try:
        with build_opener(ProxyHandler({}), NoRedirect).open(
            req, timeout=2
        ) as response:
            return response.status, response.read().decode()
    except HTTPError as error:
        return error.code, error.read().decode()
    except (URLError, TimeoutError, OSError):
        return 0, ""


def analytics(code: str) -> int:
    """Read the click count for the experiment link.

    Args:
        code: Short code created during preflight.

    Raises:
        RuntimeError: The analytics endpoint did not return HTTP 200.
    """
    status, body = http("/analytics/" + code)
    if status != 200:
        raise RuntimeError(f"Analytics HTTP {status}")
    return json.loads(body)["total_clicks"]


def drops() -> float:
    """Sum producer drop counters across the exposed label sets.

    Raises:
        RuntimeError: The metrics endpoint did not return HTTP 200.
    """
    status, body = http("/metrics", base_url=os.environ.get("METRICS_BASE_URL"))
    if status != 200:
        raise RuntimeError(f"Metrics HTTP {status}")
    values = [
        float(line.split()[-1])
        for line in body.splitlines()
        if line.startswith("events_dropped_total ")
        or line.startswith("events_dropped_total{")
    ]
    if not values:
        raise RuntimeError("events_dropped_total missing")
    return sum(values)


# Timing samples combine phase names, status codes and numeric durations.
def summarize(
    samples: list[dict[str, Any]],
) -> dict[str, dict[str, float | None]]:
    """Group redirect timings by phase, counting only 307 as success.

    Args:
        samples: Phase, HTTP status and elapsed milliseconds per attempt.

    Returns:
        Counts, error fraction, nearest-rank p95 and maximum latency per phase.
        Empty phases have no fraction or latency values.
    """
    result = {}
    for phase in ("before", "during", "after"):
        rows = [row for row in samples if row["phase"] == phase]
        latencies = sorted(row["latency_ms"] for row in rows)
        good = sum(row["status"] == 307 for row in rows)
        result[phase] = {
            "requests": len(rows),
            "successes": good,
            "error_rate": 1 - good / len(rows) if rows else None,
            "p95_ms": (
                latencies[math.ceil(len(rows) * 0.95) - 1] if rows else None
            ),
            "max_ms": max(latencies) if rows else None,
        }
    return result


# Phase field names distinguish counts from nullable latency measurements.
def expectations(phases: dict[str, dict[str, Any]]) -> bool:
    """Check sample size, error rate and latency bounds in every phase.

    Args:
        phases: Per-phase summaries including failed attempts.

    Returns:
        False if even one phase misses a bound.
    """
    return all(
        p["requests"] >= 10
        and p["error_rate"] < 0.01
        and p["p95_ms"] < 1000
        and p["max_ms"] < 2500
        for p in phases.values()
    )


def event_policy(
    experiment: str,
    successful: int,
    delivered: int,
    dropped: float,
    stable: bool,
) -> bool:
    """Check whether observed click delivery fits the injected fault.

    Args:
        experiment: Worker loss requires full recovery. Broker loss allows
            measured drops. Other faults bypass this check.
        successful: Redirects that returned 307.
        delivered: Clicks visible in analytics.
        dropped: Increase in reported drops.
        stable: Whether the observed count settled.

    Returns:
        Whether the applicable accounting rule holds.
    """
    if experiment == "worker_down":
        return delivered == successful and dropped == 0 and stable
    if experiment == "broker_down":
        return (
            0 <= delivered <= successful
            and dropped >= 0
            and delivered + dropped == successful
            and stable
        )
    return True


class Controller:
    """Disrupt one service and retain enough state to attempt recovery.

    Attributes:
        experiment: Fault requested by the operator.
        backend: Compose or kind control plane.
        service: Compose service selected for the fault.
        restore_needed: Whether recovery is still pending.
        replicas: Original kind worker count after preflight.
        base: Command prefix scoped to the profile or cluster.
    """

    def __init__(self, experiment: str) -> None:
        """Select the control command without contacting the stack.

        Args:
            experiment: Fault that determines which service is targeted.

        Raises:
            ValueError: Unsupported backend, bus, kind fault or context.
        """
        self.experiment = experiment
        self.backend = os.environ.get("CHAOS_BACKEND", "compose")
        bus = os.environ.get("EVENT_BUS", "redis_streams")
        if bus not in ("redis_streams", "kafka"):
            raise ValueError("EVENT_BUS must be redis_streams or kafka")
        self.service = "worker-redis" if bus == "redis_streams" else "worker"
        if experiment != "worker_down":
            self.service = (
                "kafka"
                if experiment == "broker_down" and bus == "kafka"
                else "redis"
            )
        self.restore_needed = False
        self.replicas: int | None = None
        if self.backend == "kind":
            if experiment != "worker_down":
                raise ValueError(
                    "kind supports worker_down only; "
                    "use Compose for broker/Redis faults"
                )
            context = os.environ.get("KUBE_CONTEXT", "")
            if not context.startswith("kind-"):
                raise ValueError(
                    "Set KUBE_CONTEXT explicitly to a kind-* context"
                )
            self.base = ["kubectl", "--context", context, "-n", "url-shortener"]
        elif self.backend == "compose":
            self.base = [
                "docker",
                "compose",
                "--profile",
                "redis-streams" if bus == "redis_streams" else "kafka",
            ]
        else:
            raise ValueError("CHAOS_BACKEND must be compose or kind")

    def command(self, args: list[str]) -> str:
        """Run a control command with a 150-second deadline.

        Args:
            args: Arguments following the configured command prefix.

        Returns:
            Standard output as text.

        Raises:
            subprocess.CalledProcessError: The command returned nonzero.
            subprocess.TimeoutExpired: The command exceeded the deadline.
        """
        return subprocess.check_output(
            self.base + args, timeout=150, stderr=subprocess.PIPE, text=True
        )

    def preflight(self) -> None:
        """Record the original worker scale or check Compose service state.

        Raises:
            RuntimeError: The target is already down.
        """
        if self.backend == "kind":
            self.replicas = int(
                self.command(
                    [
                        "get",
                        "deployment/worker",
                        "-o",
                        "jsonpath={.spec.replicas}",
                    ]
                )
            )
            if self.replicas < 1:
                raise RuntimeError("Worker must initially be running")
        else:
            running = self.command(
                ["ps", "--status", "running", "--services"]
            ).splitlines()
            if self.service not in running:
                raise RuntimeError(f"Expected running service: {self.service}")

    def fault(self) -> None:
        """Mark recovery pending before scaling, pausing or stopping the
        target.
        """
        self.restore_needed = (
            True  # recover even if the command partially fails
        )
        if self.backend == "kind":
            self.command(["scale", "deployment/worker", "--replicas=0"])
            self.command(
                [
                    "wait",
                    "--for=delete",
                    "pod",
                    "-l",
                    "app=worker",
                    "--timeout=120s",
                ]
            )
        else:
            action = "pause" if self.experiment == "broker_down" else "stop"
            self.command([action, self.service])

    def restore(self) -> None:
        """Undo a pending fault, clearing the recovery flag only on success."""
        if not self.restore_needed:
            return
        if self.backend == "kind":
            self.command(
                ["scale", "deployment/worker", f"--replicas={self.replicas}"]
            )
            self.command(
                ["rollout", "status", "deployment/worker", "--timeout=120s"]
            )
        else:
            action = "unpause" if self.experiment == "broker_down" else "start"
            self.command([action, self.service])
        self.restore_needed = False


def main(experiment: str, *, allow_remote: bool = False) -> int:
    """Probe a fresh link before, during and after an injected outage.

    Args:
        experiment: Fault to apply after checking service and link health.
        allow_remote: Permit remote HTTP origins only.

    Returns:
        Zero for a passing report or one for failure. Recovery is attempted
        even after a partial fault.
    """
    out = Path("chaos/results")
    path = out / (
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        + f"-{experiment}.json"
    )
    result = {
        "experiment": experiment,
        "passed": False,
        "expectations": "each phase >=10 samples, success >99%, "
        "p95<1000ms, max<2500ms",
        "event_bus": os.environ.get("EVENT_BUS", "redis_streams"),
        "backend": os.environ.get("CHAOS_BACKEND", "compose"),
    }
    # Each sample mixes a phase label with numeric observations.
    samples = []
    stop = threading.Event()
    phase = ["before"]
    thread = None
    controller = None

    def interrupted(signum: int, frame: FrameType | None) -> None:
        """Turn an interrupt into an exception so cleanup can run."""
        raise RuntimeError("Interrupted; restoring service")

    refusal = "Invalid, remote or unresolved HTTP origin"
    try:
        _check_origins(allow_remote)
        refusal = ""
        out.mkdir(parents=True, exist_ok=True)
        signal.signal(signal.SIGTERM, interrupted)
        signal.signal(signal.SIGINT, interrupted)
        if not os.environ.get("API_KEY"):
            raise ValueError("Set API_KEY to a read/write key")
        result["stage"] = "preflight (API_KEY, services, health)"
        refusal = "Cannot verify a local Docker or kind target"
        controller = Controller(experiment)
        _check_control(controller)
        refusal = ""
        controller.preflight()
        if http("/health")[0] != 200:
            raise RuntimeError("API must initially be healthy")
        status, body = http(
            "/shorten", "POST", {"long_url": "https://example.com/chaos"}
        )
        if status != 200:
            raise RuntimeError(f"Shorten HTTP {status}")
        code = json.loads(body)["short_code"]
        if analytics(code) != 0:
            raise RuntimeError(
                "Fresh link already has clicks; isolate this run"
            )
        result["stage"] = "read API drop counter (metrics endpoint)"
        baseline_drops = drops()
        result["short_code"] = code

        def load() -> None:
            """Collect phase-tagged redirect samples until shutdown."""
            while not stop.is_set():
                started = time.monotonic()
                label = phase[0]
                status, _ = http("/" + code)
                samples.append(
                    {
                        "phase": label,
                        "status": status,
                        "latency_ms": (time.monotonic() - started) * 1000,
                    }
                )
                stop.wait(max(0, 0.5 - (time.monotonic() - started)))

        result["stage"] = "before load"
        thread = threading.Thread(target=load, daemon=True)
        thread.start()
        time.sleep(20)
        # Control commands may take time;
        # transitions remain in the during phase.
        phase[0] = "during"
        result["stage"] = "inject fault"
        controller.fault()
        time.sleep(20)
        result["stage"] = "restore service"
        controller.restore()
        phase[0] = "after"
        time.sleep(20)
        stop.set()
        thread.join(timeout=5)
        if thread.is_alive():
            raise RuntimeError("Load thread did not stop")
        phases = summarize(samples)
        result["phases"] = phases
        successful = sum(row["status"] == 307 for row in samples)
        # Fixed observation window allows pending batches/retries
        # and late duplicates.
        result["stage"] = "observe analytics recovery"
        observed = []
        for _ in range(30):
            observed.append(analytics(code))
            time.sleep(2)
        delivered = observed[-1]
        lost_metric = drops() - baseline_drops
        result.update(
            successful_redirects=successful,
            analytics_count=delivered,
            events_dropped_delta=lost_metric,
            analytics_observations=observed,
        )
        stable = len(set(observed[-5:])) == 1
        healthy = http("/health")[0] == 200
        policy_ok = event_policy(
            experiment, successful, delivered, lost_metric, stable
        )
        result["policy_ok"] = policy_ok
        result["recovered_health"] = healthy
        result["stage"] = "evaluate expectations"
        result["passed"] = expectations(phases) and policy_ok and healthy
    except Exception as error:
        # Exception messages from HTTP/subprocess can contain credentials:
        # type only.
        if refusal:
            print(f"FAIL: {refusal}", file=sys.stderr)
        result["failure_type"] = type(error).__name__
    finally:
        stop.set()
        if thread:
            thread.join(timeout=5)
        if controller:
            try:
                controller.restore()
            except Exception as error:
                result["recovery_error"] = type(error).__name__
                result["passed"] = False
        result["samples"] = samples
        try:
            out.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(result, indent=2) + "\n")
        except OSError:
            print("FAIL: cannot write chaos report", file=sys.stderr)
            result["passed"] = False
    print(
        f'{"PASS" if result["passed"] else "FAIL"}: {experiment}; result={path}'
    )
    return 0 if result["passed"] else 1


def _cli(args: list[str]) -> int:
    """Accept one known fault and an optional HTTP-only override."""
    args = args.copy()
    remote = "--allow-remote" in args
    if remote:
        args.remove("--allow-remote")
    if len(args) != 1 or args[0] not in {
        "worker_down",
        "redis_down",
        "broker_down",
    }:
        raise SystemExit(
            "FAIL: expected an experiment and optional --allow-remote"
        )
    return main(args[0], allow_remote=remote)


if __name__ == "__main__":
    raise SystemExit(_cli(sys.argv[1:]))

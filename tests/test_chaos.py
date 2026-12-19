import importlib.util
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "chaos_run", "scripts/chaos/run.py"
)
chaos = importlib.util.module_from_spec(spec)
spec.loader.exec_module(chaos)


def test_explicit_latency_success_and_sample_thresholds():
    rows = [
        {"phase": phase, "status": 307, "latency_ms": 20}
        for phase in ("before", "during", "after")
        for _ in range(40)
    ]
    assert chaos.expectations(chaos.summarize(rows))
    rows[40]["status"] = 503
    assert not chaos.expectations(chaos.summarize(rows))
    rows[40]["status"] = 307
    rows[40]["latency_ms"] = 3000
    assert not chaos.expectations(chaos.summarize(rows))
    assert not chaos.expectations(chaos.summarize([]))


@pytest.mark.parametrize(
    "delivered,dropped,stable,worker,broker",
    [
        (100, 0, True, True, True),
        (90, 10, True, False, True),
        (90, 0, True, False, False),
        (101, 0, True, False, False),
        (100, 1, True, False, False),
        (100, 0, False, False, False),
    ],
)
def test_event_accounting(delivered, dropped, stable, worker, broker):
    assert (
        chaos.event_policy("worker_down", 100, delivered, dropped, stable)
        == worker
    )
    assert (
        chaos.event_policy("broker_down", 100, delivered, dropped, stable)
        == broker
    )


def test_partial_pause_failure_still_restores(monkeypatch):
    monkeypatch.setenv("CHAOS_BACKEND", "compose")
    monkeypatch.setenv("EVENT_BUS", "redis_streams")
    controller = chaos.Controller("broker_down")
    calls = []

    def command(args):
        calls.append(args)
        if args[0] == "pause":
            raise RuntimeError("partial failure")

    monkeypatch.setattr(controller, "command", command)
    with pytest.raises(RuntimeError):
        controller.fault()
    controller.restore()
    assert calls == [["pause", "redis"], ["unpause", "redis"]]
    assert not controller.restore_needed


def test_kind_restores_original_replica_count(monkeypatch):
    monkeypatch.setenv("CHAOS_BACKEND", "kind")
    monkeypatch.setenv("KUBE_CONTEXT", "kind-chaos")
    controller = chaos.Controller("worker_down")
    calls = []

    def command(args):
        calls.append(args)
        return "2" if args[0] == "get" else ""

    monkeypatch.setattr(controller, "command", command)
    controller.preflight()
    controller.fault()
    controller.restore()
    assert ["scale", "deployment/worker", "--replicas=2"] in calls


def test_missing_key_writes_failure_without_fault(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("API_KEY", raising=False)
    monkeypatch.setattr(chaos.signal, "signal", lambda *args: None)
    assert chaos.main("redis_down") == 1
    result = json.loads(next(Path("chaos/results").glob("*.json")).read_text())
    assert result["passed"] is False
    assert result["samples"] == []
    assert result["failure_type"] == "ValueError"


def test_drop_counter_uses_internal_metrics_endpoint(monkeypatch):
    monkeypatch.setenv("METRICS_BASE_URL", "http://127.0.0.1:18002")
    calls = []

    def request(path, **kwargs):
        calls.append((path, kwargs))
        return 200, "events_dropped_total 3.0\n"

    monkeypatch.setattr(chaos, "http", request)
    assert chaos.drops() == 3
    assert calls == [("/metrics", {"base_url": "http://127.0.0.1:18002"})]


@pytest.fixture
def guarded(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("API_KEY", "private-sentinel")
    monkeypatch.setenv("BASE_URL", "https://api.test")
    monkeypatch.setenv("METRICS_BASE_URL", "https://metrics.test")
    monkeypatch.setenv("CHAOS_BACKEND", "compose")
    monkeypatch.setenv("EVENT_BUS", "redis_streams")
    monkeypatch.delenv("DOCKER_HOST", raising=False)
    answers = {"api.test": ["127.1.2.3", "::1"], "metrics.test": ["::1"]}

    def resolve(host, port, **kwargs):
        return [(0, 0, 0, "", (ip, 0)) for ip in answers[host]]

    def forbidden(*args, **kwargs):
        pytest.fail("Unexpected external operation")

    monkeypatch.setattr(chaos.socket, "getaddrinfo", resolve)
    monkeypatch.setattr(chaos.subprocess, "check_output", forbidden)
    monkeypatch.setattr(chaos.signal, "signal", lambda *args: None)
    monkeypatch.setattr(chaos, "build_opener", forbidden)
    monkeypatch.setattr(chaos.Controller, "preflight", forbidden)
    return answers


def test_all_loopback_answers_allowed(guarded):
    chaos._check_origins(False)


@pytest.mark.parametrize("host", ["api.test", "metrics.test"])
@pytest.mark.parametrize(
    "addresses", [[], ["192.0.2.1"], ["::1", "2001:db8::1"]]
)
def test_untrusted_dns_stops_before_control(guarded, host, addresses, capsys):
    guarded[host] = addresses
    assert chaos._cli(["redis_down"]) == 1
    assert "FAIL" in capsys.readouterr().out
    report = next(Path("chaos/results").glob("*.json")).read_text()
    assert "private-sentinel" not in report
    assert json.loads(report)["samples"] == []


def test_remote_warning_precedes_resolution(guarded, monkeypatch, capsys):
    guarded["api.test"] = ["192.0.2.1"]
    original = chaos.socket.getaddrinfo
    seen = []

    def resolve(host, *args, **kwargs):
        if not seen:
            warning = capsys.readouterr().err
            assert "WARNING" in warning
            assert "https://api.test" in warning
            assert "https://metrics.test" in warning
            assert "private-sentinel" not in warning
        seen.append(host)
        return original(host, *args, **kwargs)

    monkeypatch.setattr(chaos.socket, "getaddrinfo", resolve)
    chaos._check_origins(True)
    assert seen == ["api.test", "metrics.test"]


def test_unsafe_origin_never_printed(guarded, monkeypatch, capsys):
    monkeypatch.setenv("BASE_URL", "https://private-sentinel@api.test")
    assert chaos._cli(["worker_down", "--allow-remote"]) == 1
    output = capsys.readouterr()
    assert "private-sentinel" not in output.out + output.err


@pytest.mark.parametrize(
    "override", [None, "https://metrics.test", "https://api.test"]
)
def test_metrics_never_receive_credentials(guarded, monkeypatch, override):
    from unittest.mock import MagicMock

    opener = MagicMock()
    opener.open.return_value.__enter__.return_value.read.return_value = b""
    monkeypatch.setattr(chaos, "build_opener", lambda *args: opener)
    chaos.http("/metrics", base_url=override)
    req = opener.open.call_args.args[0]
    assert req.header_items() == []
    chaos.http("/health")
    api = opener.open.call_args.args[0]
    assert api.get_header("X-api-key") == "private-sentinel"


@pytest.mark.parametrize(
    "endpoint", ["unix:///tmp/docker.sock", "npipe:////./pipe/docker_engine"]
)
def test_local_docker(guarded, monkeypatch, endpoint):
    def inspect(args, **kwargs):
        assert args[:3] == ["docker", "context", "inspect"]
        return endpoint

    monkeypatch.setattr(chaos.subprocess, "check_output", inspect)
    chaos._check_control(chaos.Controller("worker_down"))


@pytest.mark.parametrize(
    "endpoint",
    [
        "ssh://remote.test",
        "tcp://127.0.0.1:2375",
        "npipe:////remote/pipe/docker_engine",
    ],
)
def test_remote_docker_refused_even_with_flag(guarded, monkeypatch, endpoint):
    monkeypatch.setattr(
        chaos.subprocess, "check_output", lambda *a, **kw: endpoint
    )
    assert chaos._cli(["--allow-remote", "broker_down"]) == 1


def test_remote_docker_host_override_refused(guarded, monkeypatch):
    monkeypatch.setenv("DOCKER_HOST", "tcp://remote.test:2375")
    assert chaos.main("redis_down", allow_remote=True) == 1


@pytest.mark.parametrize("context", ["external", "kind-sample"])
def test_remote_kind_refused_even_with_flag(guarded, monkeypatch, context):
    monkeypatch.setenv("CHAOS_BACKEND", "kind")
    monkeypatch.setenv("KUBE_CONTEXT", context)
    guarded["cluster.test"] = ["::1", "192.0.2.2"]
    calls = []

    def inspect(args, **kwargs):
        calls.append(args)
        assert args[:3] == ["kubectl", "--context", "kind-sample"]
        assert "view" in args and "--minify" in args
        return "https://cluster.test:6443"

    monkeypatch.setattr(chaos.subprocess, "check_output", inspect)
    assert chaos.main("worker_down", allow_remote=True) == 1
    assert len(calls) == int(context.startswith("kind-"))


def test_local_kind_allowed(guarded, monkeypatch):
    monkeypatch.setenv("CHAOS_BACKEND", "kind")
    monkeypatch.setenv("KUBE_CONTEXT", "kind-test")
    monkeypatch.setattr(
        chaos.Controller, "command", lambda *_: "https://api.test:6443"
    )
    chaos._check_control(chaos.Controller("worker_down"))


def test_unresolved_host_is_redacted(guarded, monkeypatch, capsys):
    def unavailable(*args, **kwargs):
        raise chaos.socket.gaierror("private-sentinel")

    monkeypatch.setattr(chaos.socket, "getaddrinfo", unavailable)
    assert chaos.main("worker_down") == 1
    error = capsys.readouterr().err
    assert "unresolved" in error and "private-sentinel" not in error


def test_remote_cli_accepts_http_only(guarded, monkeypatch, capsys):
    guarded["metrics.test"] = ["192.0.2.20"]
    calls = []

    def inspect(args, **kwargs):
        calls.append(args[:3])
        return "ssh://private-sentinel@remote.test"

    monkeypatch.setattr(chaos.subprocess, "check_output", inspect)
    assert chaos._cli(["--allow-remote", "worker_down"]) == 1
    assert calls == [["docker", "context", "inspect"]]
    error = capsys.readouterr().err
    assert "WARNING" in error and "local Docker" in error
    assert "private-sentinel" not in error

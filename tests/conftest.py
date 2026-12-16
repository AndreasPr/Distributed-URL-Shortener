import os
import shutil
import subprocess
import sys
import time
import uuid

import pytest
from sqlalchemy import create_engine
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

PROJECT_ROOT = os.path.dirname(os.path.dirname(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# register Analytics model on shared Base
import app.models.analytics  # noqa: E402 - after path setup
import app.models.api_key  # noqa: E402,F401 - register after path setup
from app.models.url import Base  # noqa: E402 - after path setup


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    from app.models.identity import DEFAULT_WORKSPACE_ID
    from app.models.identity import Workspace

    session.add(
        Workspace(
            id=DEFAULT_WORKSPACE_ID, name="Legacy workspace", slug="legacy"
        )
    )
    session.commit()

    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def postgres():
    if os.environ.get("RUN_DOCKER_TESTS") != "1":
        pytest.skip("Requires Docker: run RUN_DOCKER_TESTS=1 pytest -m docker")
    if not shutil.which("docker"):
        pytest.fail("RUN_DOCKER_TESTS=1 but docker is not installed")
    name = "url-shortener-migrations-" + uuid.uuid4().hex[:12]
    # Disposable local container, no persistent volume or real credentials.
    subprocess.run(
        [
            "docker",
            "run",
            "--detach",
            "--rm",
            "--name",
            name,
            "-e",
            "POSTGRES_HOST_AUTH_METHOD=trust",
            "-p",
            "127.0.0.1::5432",
            "postgres:16.13-alpine",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    engine = None
    try:
        port = (
            subprocess.check_output(
                ["docker", "port", name, "5432/tcp"], text=True
            )
            .strip()
            .rsplit(":", 1)[1]
        )
        engine = create_engine(
            "postgresql+psycopg2://postgres@127.0.0.1:" + port + "/postgres",
            connect_args={"connect_timeout": 1},
        )
        for _ in range(60):
            try:
                with engine.connect() as connection:
                    connection.execute(text("SELECT 1"))
                break
            except OperationalError:
                time.sleep(0.5)
        else:
            pytest.fail(
                "Disposable PostgreSQL did not become ready in 30 seconds"
            )
        yield engine
    finally:
        if engine is not None:
            engine.dispose()
        subprocess.run(
            ["docker", "rm", "-f", name], check=True, capture_output=True
        )


@pytest.fixture(autouse=True)
def isolated_cache(monkeypatch):
    # Prevent global breaker/flight state leaking between tests or real
    # Redis I/O.
    from cache_fakes import FakeRedis

    import app.api.routes as routes
    from app.cache.circuit_breaker import CircuitBreaker
    import app.cache.redis_client as cache
    from app.cache.singleflight import SingleFlight
    from app.observability.metrics import circuit_breaker_state
    import app.services.url_service as service

    fake = FakeRedis()
    monkeypatch.setattr(cache, "redis_client", fake)
    monkeypatch.setattr(routes, "redis_client", fake)
    monkeypatch.setattr(cache, "breaker", CircuitBreaker())
    monkeypatch.setattr(service, "loads", SingleFlight())
    circuit_breaker_state.set(0)
    return fake


@pytest.fixture
def auth_key(db_session):
    from datetime import datetime
    from datetime import timedelta

    from app.models.identity import User
    from app.services.api_keys import create_key
    from app.services.user_auth import DEMO_USERS
    from app.services.user_auth import seed_demo_users

    seed_demo_users(db_session)
    owner = db_session.get(User, DEMO_USERS["owner"])
    owner.created_at = datetime.utcnow() - timedelta(days=2)
    db_session.commit()
    return create_key(
        db_session,
        "test client",
        ["read", "write"],
        created_by_user_id=owner.id,
    )


def pytest_addoption(parser):
    parser.addoption(
        "--run-integration",
        action="store_true",
        default=False,
        help="Start disposable Docker services for integration tests",
    )


def pytest_collection_modifyitems(config, items):
    if not config.getoption("--run-integration"):
        skip = pytest.mark.skip(
            reason="Use make test-integration (Docker required)"
        )
        for item in items:
            if "integration" in item.keywords:
                item.add_marker(skip)


@pytest.fixture
def owned_key(db_session):
    (
        "Real verified-owner API keys for endpoint tests "
        "(legacy keys remain testable)."
    )
    from datetime import datetime
    from datetime import timedelta

    from app.models.identity import DEFAULT_WORKSPACE_ID
    from app.models.identity import User
    from app.models.identity import WorkspaceMember
    from app.services.api_keys import create_key

    def create(db, name, scopes, *, workspace_id=DEFAULT_WORKSPACE_ID):
        subject = str(uuid.uuid4())
        db.add(
            User(
                id=subject,
                email="fixture@example.test",
                email_verified=True,
                created_at=datetime.utcnow() - timedelta(days=2),
            )
        )
        db.add(
            WorkspaceMember(
                workspace_id=workspace_id, user_id=subject, role="owner"
            )
        )
        db.commit()
        return create_key(
            db,
            name,
            scopes,
            workspace_id=workspace_id,
            created_by_user_id=subject,
        )

    return create

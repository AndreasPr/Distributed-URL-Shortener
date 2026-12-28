"""Resolve environment settings and reject unsafe startup combinations.

Import evaluates the configuration once per process. These checks parse
addresses and limits without connecting to a provider or loading database
overrides.
"""

import ipaddress
import math
import os
import re
from urllib.parse import unquote
from urllib.parse import urlsplit


def local_origin(origin: str) -> bool:
    """Recognize localhost names and loopback literals without DNS.

    Args:
        origin: Origin to parse, including its scheme.

    Returns:
        True for localhost and its subdomains, loopback addresses and IPv4
        loopback embedded in IPv6. Other hostnames are not resolved.

    Raises:
        ValueError: The URL parser rejects the authority.
    """
    host = (urlsplit(origin).hostname or "").rstrip(".")
    if host == "localhost" or host.endswith(".localhost"):
        return True
    try:
        address = ipaddress.ip_address(host)
        return address.is_loopback or (
            isinstance(address, ipaddress.IPv6Address)
            and address.ipv4_mapped is not None
            and address.ipv4_mapped.is_loopback
        )
    except ValueError:
        return False


def validate_production_redis_url(value: str) -> None:
    """Require TLS except for a Render private host on the standard port.

    Args:
        value: Redis connection URL. Query options and fragments are forbidden
            so connection settings cannot override transport checks.

    Raises:
        ValueError: The scheme, host, port or URL options violate the policy.
    """
    try:
        parsed = urlsplit(value)
        host = parsed.hostname or ""
        port = parsed.port
        allowed = bool(host) and parsed.scheme == "rediss"
        if parsed.scheme == "redis":
            allowed = bool(
                re.fullmatch(r"red-[a-z0-9]{1,59}", host)
            ) and port in {
                None,
                6379,
            }
        if allowed and not parsed.query and not parsed.fragment:
            return
    except ValueError:
        pass
    raise ValueError(
        "Production REDIS_URL requires rediss:// or a Render private "
        "redis://red-<alphanumeric-id>:6379 host; query options are forbidden"
    )


def billing_flag(name: str, default: bool = False) -> bool:
    """Parse a billing switch without including invalid input in errors."""
    raw = os.getenv(name, "").strip().lower()
    if not raw:
        return default
    if raw not in {"true", "false", "1", "0"}:
        raise ValueError(f"Invalid {name}")
    return raw in {"true", "1"}


def billing_number(name: str, default: int, maximum: int = 100000000) -> int:
    """Bound enabled catalog values and redact even conversion failures."""
    raw = os.getenv(name) or str(default)
    if not re.fullmatch(r"[0-9]{1,9}", raw) or not 1 <= int(raw) <= maximum:
        raise ValueError(f"Invalid {name}")
    return int(raw)


class BillingSettings:
    """Read deployment-owned billing options once, without network access.

    Disabled deployments ignore credentials and optional overrides.
    """

    BILLING_CHECKOUT_PAUSED = billing_flag("BILLING_CHECKOUT_PAUSED")
    BILLING_ENABLED = billing_flag("BILLING_ENABLED")
    STRIPE_SECRET_KEY = (
        os.getenv("STRIPE_SECRET_KEY") or "" if BILLING_ENABLED else ""
    )
    STRIPE_WEBHOOK_SECRET = (
        os.getenv("STRIPE_WEBHOOK_SECRET") or "" if BILLING_ENABLED else ""
    )
    STRIPE_API_VERSION = (
        os.getenv("STRIPE_API_VERSION") or "2026-12-16.endive"
        if BILLING_ENABLED
        else "2026-12-16.endive"
    )
    STRIPE_PRICE_PRO_MONTHLY = (
        os.getenv("STRIPE_PRICE_PRO_MONTHLY") or "" if BILLING_ENABLED else ""
    )
    STRIPE_PRICE_PRO_YEARLY = (
        os.getenv("STRIPE_PRICE_PRO_YEARLY") or "" if BILLING_ENABLED else ""
    )
    STRIPE_PRICE_TEAM_MONTHLY = (
        os.getenv("STRIPE_PRICE_TEAM_MONTHLY") or "" if BILLING_ENABLED else ""
    )
    STRIPE_PRICE_TEAM_YEARLY = (
        os.getenv("STRIPE_PRICE_TEAM_YEARLY") or "" if BILLING_ENABLED else ""
    )
    STRIPE_ALLOW_LIVE = (
        billing_flag("STRIPE_ALLOW_LIVE") if BILLING_ENABLED else False
    )
    BILLING_PAST_DUE_GRACE_DAYS = (
        billing_number("BILLING_PAST_DUE_GRACE_DAYS", 7, 365)
        if BILLING_ENABLED
        else 7
    )
    PRO_DAILY_LINKS = (
        billing_number("PRO_DAILY_LINKS", 200, 99999999)
        if BILLING_ENABLED
        else 200
    )
    PRO_WORKSPACE_LINKS = (
        billing_number("PRO_WORKSPACE_LINKS", 5000, 99999999)
        if BILLING_ENABLED
        else 5000
    )
    PRO_WORKSPACE_MEMBERS = (
        billing_number("PRO_WORKSPACE_MEMBERS", 10, 100000)
        if BILLING_ENABLED
        else 10
    )
    PRO_WORKSPACE_API_KEYS = (
        billing_number("PRO_WORKSPACE_API_KEYS", 10, 100000)
        if BILLING_ENABLED
        else 10
    )
    PRO_BULK_ROWS = (
        billing_number("PRO_BULK_ROWS", 1000, 100000)
        if BILLING_ENABLED
        else 1000
    )
    PRO_BIO_LINKS = (
        billing_number("PRO_BIO_LINKS", 25, 100) if BILLING_ENABLED else 25
    )
    PRO_MONTHLY_CENTS = (
        billing_number("PRO_MONTHLY_CENTS", 900, 99999999)
        if BILLING_ENABLED
        else 900
    )
    PRO_YEARLY_CENTS = (
        billing_number("PRO_YEARLY_CENTS", 9000, 99999999)
        if BILLING_ENABLED
        else 9000
    )
    PRO_BULK_ENABLED = (
        billing_flag("PRO_BULK_ENABLED", True) if BILLING_ENABLED else True
    )
    PRO_PASSWORD_ENABLED = (
        billing_flag("PRO_PASSWORD_ENABLED", True) if BILLING_ENABLED else True
    )
    TEAM_DAILY_LINKS = (
        billing_number("TEAM_DAILY_LINKS", 1000, 99999999)
        if BILLING_ENABLED
        else 1000
    )
    TEAM_WORKSPACE_LINKS = (
        billing_number("TEAM_WORKSPACE_LINKS", 50000, 99999999)
        if BILLING_ENABLED
        else 50000
    )
    TEAM_WORKSPACE_MEMBERS = (
        billing_number("TEAM_WORKSPACE_MEMBERS", 50, 100000)
        if BILLING_ENABLED
        else 50
    )
    TEAM_WORKSPACE_API_KEYS = (
        billing_number("TEAM_WORKSPACE_API_KEYS", 50, 100000)
        if BILLING_ENABLED
        else 50
    )
    TEAM_BULK_ROWS = (
        billing_number("TEAM_BULK_ROWS", 5000, 100000)
        if BILLING_ENABLED
        else 5000
    )
    TEAM_BIO_LINKS = (
        billing_number("TEAM_BIO_LINKS", 50, 100) if BILLING_ENABLED else 50
    )
    TEAM_MONTHLY_CENTS = (
        billing_number("TEAM_MONTHLY_CENTS", 2900, 99999999)
        if BILLING_ENABLED
        else 2900
    )
    TEAM_YEARLY_CENTS = (
        billing_number("TEAM_YEARLY_CENTS", 29000, 99999999)
        if BILLING_ENABLED
        else 29000
    )
    TEAM_BULK_ENABLED = (
        billing_flag("TEAM_BULK_ENABLED", True) if BILLING_ENABLED else True
    )
    TEAM_PASSWORD_ENABLED = (
        billing_flag("TEAM_PASSWORD_ENABLED", True) if BILLING_ENABLED else True
    )

    STRIPE_MODE = "disabled"
    if BILLING_ENABLED:
        if not re.fullmatch(
            r"(?:sk|rk)_(?:test|live)_[a-zA-Z0-9]+", STRIPE_SECRET_KEY
        ):
            raise ValueError("Invalid STRIPE_SECRET_KEY")
        STRIPE_MODE = STRIPE_SECRET_KEY.split("_")[1]
        if STRIPE_MODE == "live" and not STRIPE_ALLOW_LIVE:
            raise ValueError("Live billing requires STRIPE_ALLOW_LIVE")
        if not re.fullmatch(r"whsec_[a-zA-Z0-9]+", STRIPE_WEBHOOK_SECRET):
            raise ValueError("Invalid STRIPE_WEBHOOK_SECRET")
        if not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}(?:[.][a-z]+)?", STRIPE_API_VERSION
        ):
            raise ValueError("Invalid STRIPE_API_VERSION")
        prices = {
            STRIPE_PRICE_PRO_MONTHLY,
            STRIPE_PRICE_PRO_YEARLY,
            STRIPE_PRICE_TEAM_MONTHLY,
            STRIPE_PRICE_TEAM_YEARLY,
        }
        if len(prices) != 4 or not all(
            re.fullmatch(r"price_[A-Za-z0-9]+", v) for v in prices
        ):
            raise ValueError("Four distinct Stripe price IDs required")


def billing_url(origin: str, name: str, enabled: bool) -> str:
    """Restrict checkout returns to the configured web origin."""
    outcome = "success" if name == "BILLING_SUCCESS_URL" else "cancel"
    value = (os.getenv(name) if enabled else None) or (
        f"/app/settings/billing?checkout={outcome}"
    )
    if value.startswith("/"):
        value = origin + value
    if (
        not value.startswith(origin + "/")
        or "\\" in value
        or not value.isprintable()
    ):
        raise ValueError(f"Invalid {name}")
    return value


class Settings(BillingSettings):
    """Read process defaults before constructing clients or serving traffic.

    Invalid combinations can raise ValueError during import. Treat these
    class attributes as a startup snapshot. Changing the environment later
    does not reload them.

    Attributes:
        ENVIRONMENT: Deployment mode controlling production safety checks.
        APP_ROLE: Selects API, worker or combined operation.
        AUTH_MODE: Authentication provider selection.
        SUPABASE_URL: Project origin for provider verification.
        PLATFORM_ADMIN_EMAILS: Addresses eligible for platform access.
        JWKS_CACHE_TTL: Lifetime of cached verification keys in seconds.
        CORS_ORIGINS: Browser origins accepted for cross-origin calls.
        CLIENT_IP_MODE: Whether to use peers alone or trust proxy forwarding.
        TRUSTED_PROXIES: Networks allowed to supply client addresses.
        MAX_REQUEST_BODY_BYTES: General request size ceiling.
        DB_URL: PostgreSQL connection string, with DATABASE_URL taking priority.
        REDIS_URL: Connection string shared by cache and stream clients.
        EVENT_BUS: Transport selection for background processing.
        EVENT_BATCH_SIZE: Maximum records requested per Kafka poll.
        EVENT_QUEUE_SIZE: Capacity for pending events.
        EVENT_CLAIM_IDLE_MS: Idle interval before stream reclamation.
        FLAGS_CACHE_TTL_SECONDS: Refresh interval for runtime controls.
        FLAGS_STATEMENT_TIMEOUT_MS: Query budget for a refresh.
        FREE_DAILY_LINKS: Daily creation allowance per user on the free plan.
        FREE_WORKSPACE_LINKS: Free workspace link limit.
        BULK_IMPORT_MAX_ROWS: Configured upper bound on import size.
        LLM_DAILY_BUDGET: Daily allowance for classification calls.
        SIGNUPS_ENABLED: Whether new accounts may be provisioned.
        LINK_CREATION_ENABLED: Deployment gate for creating links.
        ANONYMOUS_SHORTEN_ENABLED: Opt-in ceiling on public shortening.
        ANON_ATTEMPTS_PER_MINUTE: Global public submission allowance.
        ANON_CREATES_PER_MINUTE: Short-window public creation cap.
        ANON_DAILY_CAP: Daily ceiling for anonymous links.
        PASSWORD_LINKS_ENABLED: Whether link passwords may be set.
        PASSWORD_FAILURE_THRESHOLD: Failures before unlock delays begin.
        PASSWORD_LOCK_SECONDS: Initial delay after failed verification.
        PASSWORD_MAX_LOCK_SECONDS: Upper bound on the delay.
        PASSWORD_GLOBAL_PER_MINUTE: Unlock attempts across codes per minute.
        PASSWORD_VERIFY_CONCURRENCY: Parallel password verification limit.
        BIO_PUBLISHING_ENABLED: Deployment gate for publishing profiles.
        BULK_IMPORT_ENABLED: Whether batch creation may be offered.
        BULK_BODY_BYTES: Request size limit for batch uploads.
        BULK_RATE_CAPACITY: Burst allowance for batch requests.
        BULK_RATE_REFILL: Batch tokens replenished per second.
        TURNSTILE_SECRET_KEY: Server credential for challenge verification.
        TURNSTILE_HOSTNAMES: Accepted challenge origins by hostname.
        PUBLIC_WEB_URL: Frontend base for public interstitials.
        PRODUCT_HOSTS: Product destinations excluded to avoid loops.
        SUPABASE_ANON_KEY: Project key for provider account lookups.
        SUPABASE_JWT_AUDIENCE: Required token audience.
        SUPABASE_JWT_ALGORITHMS: Allowed token signing algorithms.
        SUPABASE_LEGACY_JWT_SECRET: Optional legacy verification secret.
        LOCAL_AUTH_I_UNDERSTAND: Opt-in for non-loopback development login.
        JWKS_REFRESH_INTERVAL: Minimum seconds between key refreshes.
        AUTH_IP_RATE_CAPACITY: Authentication burst allowance by address.
        AUTH_IP_RATE_REFILL: Authentication tokens restored per second.
        WRITE_RATE_CAPACITY: Burst allowance for mutations.
        WRITE_RATE_REFILL: Write tokens restored per second.
        REDIRECT_RATE_CAPACITY: Redirect burst allowance.
        REDIRECT_RATE_REFILL: Redirect tokens restored per second.
        KAFKA_BOOTSTRAP_SERVERS: Broker addresses used for discovery.
        EVENT_TOPIC: Click delivery channel.
        EVENT_DLQ_TOPIC: Separate channel for failed click deliveries.
        EVENT_CONSUMER_GROUP: Analytics offset namespace.
        EVENT_FLUSH_INTERVAL: Worker batch flush interval in seconds.
        EVENT_PUBLISH_ATTEMPTS: Attempt budget for outbound delivery.
        EVENT_RETRY_BACKOFF: Base retry delay in seconds.
        EVENT_METRICS_PORT: Analytics worker metrics listener.
        ABUSE_TOPIC: Link assessment channel.
        ABUSE_GROUP: Classifier consumer group.
        ABUSE_DLQ_TOPIC: Channel for failed assessment messages.
        ABUSE_GRAY_LOW: Lower score threshold for additional review.
        ABUSE_GRAY_HIGH: Upper score threshold for additional review.
        ABUSE_VERDICT_TTL: Lifetime of a cached assessment in seconds.
        ABUSE_LLM_INPUT_LIMIT: Size limit on classification input.
        ABUSE_METRICS_PORT: Classifier metrics listener.
        LLM_ENABLED: Deployment gate on model calls.
        LLM_EXPLICIT: Whether the environment selected a provider.
        LLM_PROVIDER: Classifier implementation to construct.
        LLM_CONCURRENCY: Parallel inference allowance.
        LLM_TIMEOUT_SECONDS: Time budget for a provider call.
        LLM_MAX_RETRIES: Additional attempts after a retryable failure.
        LLM_BACKOFF_SECONDS: Initial delay between provider attempts.
        LLM_MAX_OUTPUT_TOKENS: Generation length budget.
        GEMINI_API_KEY: Credential for hosted Gemini inference.
        GEMINI_MIN_INTERVAL_SECONDS: Minimum spacing between Gemini calls.
        GEMINI_MODEL: Gemini model identifier.
        OLLAMA_BASE_URL: Address of the configured Ollama server.
        OLLAMA_MODEL: Model requested from Ollama.
        ANTHROPIC_API_KEY: Credential for Claude inference.
        ANTHROPIC_MODEL: Claude model identifier.
        OTEL_EXPORTER_OTLP_ENDPOINT: Base address for telemetry export.
        METRICS_PORT: Configured metrics port.
        USAGE_DATABASE_LIMIT_BYTES: Database size reference for reporting.
        USAGE_REDIS_LIMIT_BYTES: Memory reference for Redis reporting.
        USAGE_REDIS_DAILY_COMMAND_LIMIT: Daily Redis command allowance.
        USAGE_TOTAL_LINK_LIMIT: Link count reference for usage reports.
        READ_ONLY_MODE: Deployment restriction on mutations.
    """

    try:
        FLAGS_CACHE_TTL_SECONDS = int(os.getenv("FLAGS_CACHE_TTL_SECONDS", "5"))
        FLAGS_STATEMENT_TIMEOUT_MS = int(
            os.getenv("FLAGS_STATEMENT_TIMEOUT_MS", "500")
        )
        if not (
            1 <= FLAGS_CACHE_TTL_SECONDS <= 60
            and 50 <= FLAGS_STATEMENT_TIMEOUT_MS <= 2000
        ):
            raise ValueError
    except ValueError:
        raise ValueError("Invalid feature-flag refresh limits") from None
    PASSWORD_LINKS_ENABLED = (
        os.getenv("PASSWORD_LINKS_ENABLED", "true").lower() == "true"
    )
    try:
        PASSWORD_FAILURE_THRESHOLD = int(
            os.getenv("PASSWORD_FAILURE_THRESHOLD", "5")
        )
        PASSWORD_LOCK_SECONDS = int(os.getenv("PASSWORD_LOCK_SECONDS", "30"))
        PASSWORD_MAX_LOCK_SECONDS = int(
            os.getenv("PASSWORD_MAX_LOCK_SECONDS", "900")
        )
        PASSWORD_GLOBAL_PER_MINUTE = int(
            os.getenv("PASSWORD_GLOBAL_PER_MINUTE", "60")
        )
        PASSWORD_VERIFY_CONCURRENCY = int(
            os.getenv("PASSWORD_VERIFY_CONCURRENCY", "2")
        )
        if not (
            1 <= PASSWORD_FAILURE_THRESHOLD <= 20
            and 1 <= PASSWORD_LOCK_SECONDS <= PASSWORD_MAX_LOCK_SECONDS <= 900
            and 1 <= PASSWORD_GLOBAL_PER_MINUTE <= 600
            and 1 <= PASSWORD_VERIFY_CONCURRENCY <= 2
        ):
            raise ValueError
    except ValueError:
        raise ValueError("Invalid password-link limits") from None
    ANONYMOUS_SHORTEN_ENABLED = (
        os.getenv("ANONYMOUS_SHORTEN_ENABLED", "false").lower() == "true"
    )
    try:
        ANON_ATTEMPTS_PER_MINUTE = int(
            os.getenv("ANON_ATTEMPTS_PER_MINUTE", "60")
        )
        ANON_CREATES_PER_MINUTE = int(
            os.getenv("ANON_CREATES_PER_MINUTE", "10")
        )
        ANON_DAILY_CAP = int(os.getenv("ANON_DAILY_CAP", "200"))
        if not (
            1 <= ANON_ATTEMPTS_PER_MINUTE <= 6000
            and 1 <= ANON_CREATES_PER_MINUTE <= 1000
            and 1 <= ANON_DAILY_CAP <= 100000
        ):
            raise ValueError
    except ValueError:
        raise ValueError("Invalid anonymous shortening limits") from None
    BIO_PUBLISHING_ENABLED = (
        os.getenv("BIO_PUBLISHING_ENABLED", "true").lower() == "true"
    )
    try:
        FREE_BIO_PAGES = int(os.getenv("FREE_BIO_PAGES", "1"))
        FREE_BIO_LINKS = int(os.getenv("FREE_BIO_LINKS", "5"))
        if FREE_BIO_PAGES != 1 or not 1 <= FREE_BIO_LINKS <= 100:
            raise ValueError()
    except ValueError:
        raise ValueError(
            "Bio limits require one page and 1–100 links"
        ) from None

    BULK_IMPORT_ENABLED = (
        os.getenv("BULK_IMPORT_ENABLED", "true").lower() == "true"
    )
    BULK_IMPORT_MAX_ROWS = int(os.getenv("BULK_IMPORT_MAX_ROWS", "100"))
    BULK_RATE_CAPACITY = int(os.getenv("BULK_RATE_CAPACITY", "3"))
    BULK_RATE_REFILL = float(os.getenv("BULK_RATE_REFILL", "0.05"))
    BULK_BODY_BYTES = 512 * 1024
    if (
        not 1 <= BULK_IMPORT_MAX_ROWS <= 100
        or BULK_RATE_CAPACITY < 1
        or not math.isfinite(BULK_RATE_REFILL)
        or BULK_RATE_REFILL <= 0
    ):
        raise ValueError("Invalid bulk import limits")
    try:
        FREE_WORKSPACE_MEMBERS = int(os.getenv("FREE_WORKSPACE_MEMBERS", "5"))
        FREE_WORKSPACE_API_KEYS = int(os.getenv("FREE_WORKSPACE_API_KEYS", "5"))
        if (
            not 1 <= FREE_WORKSPACE_MEMBERS <= 100000
            or not 1 <= FREE_WORKSPACE_API_KEYS <= 100000
        ):
            raise ValueError
    except ValueError:
        raise ValueError("Invalid Free workspace limits") from None
    FREE_DAILY_LINKS = int(os.getenv("FREE_DAILY_LINKS", "20"))
    FREE_WORKSPACE_LINKS = int(os.getenv("FREE_WORKSPACE_LINKS", "200"))
    TURNSTILE_SECRET_KEY = os.getenv("TURNSTILE_SECRET_KEY", "")
    TURNSTILE_HOSTNAMES = tuple(
        h.strip().lower()
        for h in os.getenv("TURNSTILE_HOSTNAMES", "").split(",")
        if h.strip()
    )
    PUBLIC_WEB_URL = os.getenv(
        "PUBLIC_WEB_URL", "http://localhost:3000"
    ).rstrip("/")
    PRODUCT_HOSTS = tuple(
        h.strip().lower().rstrip(".")
        for h in os.getenv("PRODUCT_HOSTS", "localhost,127.0.0.1").split(",")
        if h.strip()
    )
    if min(FREE_DAILY_LINKS, FREE_WORKSPACE_LINKS) < 1:
        raise ValueError("Plan limits must be positive")
    parsed_web = urlsplit(PUBLIC_WEB_URL)
    if (
        parsed_web.scheme not in {"http", "https"}
        or not parsed_web.hostname
        or parsed_web.username
        or parsed_web.password
        or parsed_web.path
        or parsed_web.query
        or parsed_web.fragment
    ):
        raise ValueError("PUBLIC_WEB_URL must be an exact HTTP(S) origin")
    BILLING_SUCCESS_URL = billing_url(
        PUBLIC_WEB_URL, "BILLING_SUCCESS_URL", BillingSettings.BILLING_ENABLED
    )
    BILLING_CANCEL_URL = billing_url(
        PUBLIC_WEB_URL, "BILLING_CANCEL_URL", BillingSettings.BILLING_ENABLED
    )
    if BillingSettings.STRIPE_MODE == "live":
        try:
            live_port = parsed_web.port
        except ValueError:
            raise ValueError("Invalid live frontend port") from None
        if (
            parsed_web.scheme != "https"
            or live_port == 0
            or parsed_web.username is not None
            or any(c.isspace() or c == "\\" for c in PUBLIC_WEB_URL)
        ):
            raise ValueError("Live billing requires HTTPS return URLs")
    APP_ROLE = os.getenv("APP_ROLE", "api")
    if APP_ROLE not in {"api", "worker", "all"}:
        raise ValueError("APP_ROLE must be api, worker or all")
    ABUSE_TOPIC = os.getenv("ABUSE_TOPIC", "url-created")
    ABUSE_GROUP = os.getenv("ABUSE_GROUP", "abuse-group")
    ABUSE_DLQ_TOPIC = os.getenv("ABUSE_DLQ_TOPIC", "abuse-dlq")
    ABUSE_GRAY_LOW = float(os.getenv("ABUSE_GRAY_LOW", "0.15"))
    ABUSE_GRAY_HIGH = float(os.getenv("ABUSE_GRAY_HIGH", "0.65"))
    ABUSE_VERDICT_TTL = int(os.getenv("ABUSE_VERDICT_TTL", "3600"))
    ABUSE_LLM_INPUT_LIMIT = int(os.getenv("ABUSE_LLM_INPUT_LIMIT", "512"))
    ABUSE_METRICS_PORT = int(os.getenv("ABUSE_METRICS_PORT", "8003"))
    if not 0 <= ABUSE_GRAY_LOW < ABUSE_GRAY_HIGH <= 1:
        raise ValueError("Invalid abuse gray-zone thresholds")
    if ABUSE_VERDICT_TTL <= 0 or not 64 <= ABUSE_LLM_INPUT_LIMIT <= 2048:
        raise ValueError("Invalid abuse cache/input limits")
    LLM_EXPLICIT = bool(os.getenv("LLM_PROVIDER"))
    LLM_PROVIDER = os.getenv("LLM_PROVIDER", "fake")
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MIN_INTERVAL_SECONDS = float(
        os.getenv("GEMINI_MIN_INTERVAL_SECONDS", "5")
    )
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "")
    OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "")
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
    ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "")
    LLM_CONCURRENCY = int(os.getenv("LLM_CONCURRENCY", "2"))
    LLM_DAILY_BUDGET = int(os.getenv("LLM_DAILY_BUDGET", "100"))
    LLM_TIMEOUT_SECONDS = float(os.getenv("LLM_TIMEOUT_SECONDS", "15"))
    LLM_MAX_RETRIES = int(os.getenv("LLM_MAX_RETRIES", "2"))
    LLM_BACKOFF_SECONDS = float(os.getenv("LLM_BACKOFF_SECONDS", "0.25"))
    LLM_MAX_OUTPUT_TOKENS = int(os.getenv("LLM_MAX_OUTPUT_TOKENS", "512"))
    if LLM_PROVIDER not in {"fake", "gemini", "ollama", "claude"}:
        raise ValueError("Invalid LLM_PROVIDER")
    if (
        LLM_CONCURRENCY < 1
        or LLM_DAILY_BUDGET < 0
        or not 0 <= LLM_MAX_RETRIES <= 5
        or LLM_MAX_OUTPUT_TOKENS < 1
    ):
        raise ValueError("Invalid LLM limits")
    for duration in (
        LLM_TIMEOUT_SECONDS,
        LLM_BACKOFF_SECONDS,
        GEMINI_MIN_INTERVAL_SECONDS,
    ):
        if not math.isfinite(duration) or duration <= 0:
            raise ValueError("LLM durations must be finite and positive")
    OTEL_EXPORTER_OTLP_ENDPOINT = os.getenv(
        "OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4318"
    )
    SIGNUPS_ENABLED = os.getenv("SIGNUPS_ENABLED", "true").lower() == "true"
    LINK_CREATION_ENABLED = (
        os.getenv("LINK_CREATION_ENABLED", "true").lower() == "true"
    )
    LLM_ENABLED = os.getenv("LLM_ENABLED", "true").lower() == "true"
    READ_ONLY_MODE = os.getenv("READ_ONLY_MODE", "false").lower() == "true"
    USAGE_DATABASE_LIMIT_BYTES = int(
        os.getenv("USAGE_DATABASE_LIMIT_BYTES", "500000000")
    )
    USAGE_REDIS_LIMIT_BYTES = int(
        os.getenv("USAGE_REDIS_LIMIT_BYTES", "25000000")
    )
    # Zero means no configured command/global link quota, not proof of
    # unlimited use.
    USAGE_REDIS_DAILY_COMMAND_LIMIT = int(
        os.getenv("USAGE_REDIS_DAILY_COMMAND_LIMIT", "0")
    )
    USAGE_TOTAL_LINK_LIMIT = int(os.getenv("USAGE_TOTAL_LINK_LIMIT", "0"))
    if (
        min(
            USAGE_DATABASE_LIMIT_BYTES,
            USAGE_REDIS_LIMIT_BYTES,
            USAGE_REDIS_DAILY_COMMAND_LIMIT,
            USAGE_TOTAL_LINK_LIMIT,
        )
        < 0
    ):
        raise ValueError("Usage limits must be nonnegative")
    ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
    AUTH_MODE = os.getenv("AUTH_MODE", "apikey_only")
    SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY", "")
    PLATFORM_ADMIN_EMAILS = frozenset(
        email.strip().lower()
        for email in os.getenv("PLATFORM_ADMIN_EMAILS", "").split(",")
        if email.strip()
    )
    LOCAL_AUTH_I_UNDERSTAND = (
        os.getenv("LOCAL_AUTH_I_UNDERSTAND", "false").lower() == "true"
    )
    AUTH_IP_RATE_CAPACITY = int(os.getenv("AUTH_IP_RATE_CAPACITY", "60"))
    AUTH_IP_RATE_REFILL = float(os.getenv("AUTH_IP_RATE_REFILL", "1"))
    SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
    SUPABASE_JWT_AUDIENCE = os.getenv("SUPABASE_JWT_AUDIENCE", "authenticated")
    SUPABASE_JWT_ALGORITHMS = tuple(
        os.getenv("SUPABASE_JWT_ALGORITHMS", "RS256,ES256").split(",")
    )
    SUPABASE_LEGACY_JWT_SECRET = os.getenv("SUPABASE_LEGACY_JWT_SECRET", "")
    JWKS_CACHE_TTL = float(os.getenv("JWKS_CACHE_TTL", "600"))
    JWKS_REFRESH_INTERVAL = float(os.getenv("JWKS_REFRESH_INTERVAL", "10"))
    if AUTH_MODE not in {"supabase", "local", "apikey_only"}:
        raise ValueError("Invalid AUTH_MODE")
    if ENVIRONMENT == "production" and AUTH_MODE != "supabase":
        raise ValueError(
            "Production requires AUTH_MODE=supabase; "
            "local and apikey_only are forbidden"
        )
    if not SUPABASE_JWT_ALGORITHMS or not set(SUPABASE_JWT_ALGORITHMS) <= {
        "RS256",
        "ES256",
    }:
        raise ValueError(
            "Only RS256 and ES256 are accepted asymmetric algorithms"
        )
    if any(
        not math.isfinite(v) or v <= 0
        for v in (JWKS_CACHE_TTL, JWKS_REFRESH_INTERVAL)
    ):
        raise ValueError("JWKS durations must be finite and positive")
    if AUTH_MODE == "supabase":
        auth_url = urlsplit(SUPABASE_URL)
        if (
            auth_url.scheme != "https"
            or not auth_url.hostname
            or auth_url.username
            or auth_url.password
            or auth_url.path
            or auth_url.query
            or auth_url.fragment
        ):
            raise ValueError("SUPABASE_URL must be an HTTPS project origin")
    MAX_REQUEST_BODY_BYTES = int(os.getenv("MAX_REQUEST_BODY_BYTES", "16384"))
    if MAX_REQUEST_BODY_BYTES <= 0:
        raise ValueError("MAX_REQUEST_BODY_BYTES must be positive")
    # Accept DATABASE_URL or DB_URL for local Docker Desktop / Kubernetes
    # deployments
    DB_URL: str = os.environ.get("DATABASE_URL") or os.environ.get(
        "DB_URL", "postgresql://user:pass@localhost:5433/url_db"
    )
    REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    KAFKA_BOOTSTRAP_SERVERS = os.getenv(
        "KAFKA_BOOTSTRAP_SERVERS", "localhost:9094"
    )
    EVENT_BUS = os.getenv(
        "EVENT_BUS", "redis_streams" if APP_ROLE == "all" else "kafka"
    )
    EVENT_TOPIC = os.getenv("EVENT_TOPIC", "url-events")
    EVENT_DLQ_TOPIC = os.getenv("EVENT_DLQ_TOPIC", "url-events-dlq")
    EVENT_CONSUMER_GROUP = os.getenv("EVENT_CONSUMER_GROUP", "analytics-group")
    EVENT_BATCH_SIZE = int(
        os.getenv("EVENT_BATCH_SIZE", "10" if APP_ROLE == "all" else "100")
    )
    EVENT_FLUSH_INTERVAL = float(os.getenv("EVENT_FLUSH_INTERVAL", "5"))
    EVENT_PUBLISH_ATTEMPTS = int(os.getenv("EVENT_PUBLISH_ATTEMPTS", "60"))
    EVENT_QUEUE_SIZE = int(os.getenv("EVENT_QUEUE_SIZE", "1000"))
    EVENT_RETRY_BACKOFF = float(os.getenv("EVENT_RETRY_BACKOFF", "0.25"))
    EVENT_CLAIM_IDLE_MS = int(os.getenv("EVENT_CLAIM_IDLE_MS", "60000"))
    EVENT_METRICS_PORT = int(os.getenv("EVENT_METRICS_PORT", "8001"))
    if EVENT_BUS not in {"kafka", "redis_streams", "memory"}:
        raise ValueError("EVENT_BUS must be kafka, redis_streams or memory")
    if (
        min(
            EVENT_BATCH_SIZE,
            EVENT_FLUSH_INTERVAL,
            EVENT_QUEUE_SIZE,
            EVENT_PUBLISH_ATTEMPTS,
            EVENT_RETRY_BACKOFF,
            EVENT_CLAIM_IDLE_MS,
        )
        <= 0
    ):
        raise ValueError(
            "Event queue, batch, timer and retry settings must be positive"
        )
    if EVENT_TOPIC == EVENT_DLQ_TOPIC:
        raise ValueError("Event and dead-letter topics must differ")
    if len({ABUSE_TOPIC, ABUSE_DLQ_TOPIC, EVENT_TOPIC, EVENT_DLQ_TOPIC}) != 4:
        raise ValueError("Abuse and analytics topics must differ")
    WRITE_RATE_CAPACITY = int(os.getenv("WRITE_RATE_CAPACITY", "20"))
    WRITE_RATE_REFILL = float(os.getenv("WRITE_RATE_REFILL", "1"))
    REDIRECT_RATE_CAPACITY = int(os.getenv("REDIRECT_RATE_CAPACITY", "120"))
    REDIRECT_RATE_REFILL = float(os.getenv("REDIRECT_RATE_REFILL", "10"))
    CLIENT_IP_MODE = os.getenv("CLIENT_IP_MODE", "trusted_proxies")
    if CLIENT_IP_MODE not in {"trusted_proxies", "peer_only"}:
        raise ValueError("CLIENT_IP_MODE must be trusted_proxies or peer_only")
    TRUSTED_PROXIES = [
        value.strip()
        for value in os.getenv("TRUSTED_PROXIES", "").split(",")
        if value.strip()
    ]
    METRICS_PORT = int(os.getenv("METRICS_PORT", "0"))
    for network in TRUSTED_PROXIES:
        if ipaddress.ip_network(network, strict=False).prefixlen == 0:
            raise ValueError(
                "TRUSTED_PROXIES cannot contain unrestricted networks"
            )
    for rate in (
        AUTH_IP_RATE_CAPACITY,
        AUTH_IP_RATE_REFILL,
        WRITE_RATE_CAPACITY,
        WRITE_RATE_REFILL,
        REDIRECT_RATE_CAPACITY,
        REDIRECT_RATE_REFILL,
    ):
        if not math.isfinite(rate) or rate <= 0:
            raise ValueError(
                "Rate capacities/refill rates must be finite and positive"
            )
    CORS_ORIGINS = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:3000,http://localhost:3001,"
            "http://localhost:3002,http://localhost:3003,"
            "http://127.0.0.1:3000,http://127.0.0.1:3001,"
            "http://127.0.0.1:3002,http://127.0.0.1:3003",
        ).split(",")
        if origin.strip()
    ]

    for origin in CORS_ORIGINS:
        parsed = urlsplit(origin)
        if (
            "*" in origin
            or parsed.scheme not in {"http", "https"}
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.path
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("CORS_ORIGINS must contain exact HTTP(S) origins")
    if ENVIRONMENT == "production" and not os.getenv("CORS_ORIGINS"):
        raise ValueError("Production requires explicit CORS_ORIGINS")

    if ENVIRONMENT == "production":
        validate_production_redis_url(REDIS_URL)
        if any(local_origin(origin) for origin in CORS_ORIGINS):
            raise ValueError("Production CORS cannot contain localhost origins")
        if CLIENT_IP_MODE == "trusted_proxies" and not TRUSTED_PROXIES:
            raise ValueError(
                "Production requires explicit restricted TRUSTED_PROXIES"
            )
        for connection_url in (DB_URL, REDIS_URL):
            password = unquote(urlsplit(connection_url).password or "")
            if password and (
                password.lower().startswith(
                    ("replace_", "replace-", "your_", "your-")
                )
                or password.lower()
                in {
                    "pass",
                    "password",
                    "postgres",
                    "redis",
                    "admin",
                    "changeme",
                    "change-me",
                    "replace-me",
                    "your-password",
                }
            ):
                raise ValueError(
                    "Production refuses default database/Redis passwords"
                )
        if LLM_PROVIDER == "fake" and not os.getenv("LLM_DAILY_BUDGET"):
            raise ValueError(
                "Production fake LLM requires explicit LLM_DAILY_BUDGET"
            )

    if DB_URL.startswith("sqlite"):
        raise ValueError(
            (
                "SQLite is not supported; configure Postgres via "
                "DB_URL or DATABASE_URL."
            )
        )


settings = Settings()

"""Verify signed identities against the configured issuer and audience.

Local sessions use a process key. Hosted sessions use a configured key
source and bounded refreshes. Membership, account state and permissions
are resolved separately after signature and claim checks.
"""

from functools import lru_cache
import json
import threading
import time
from typing import Any
from uuid import UUID

from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric import rsa
import jwt
import requests

from app.core.config import settings


class InvalidToken(Exception):
    """Represent a failed identity check without retaining the credential.

    Attributes:
        reason: Internal failure category for the authentication counter.
    """

    def __init__(self, reason: str = "invalid_token") -> None:
        """Keep the rejection category for internal reporting."""
        self.reason = reason


class JWKSCache:
    """Serialize signing key lookup and refresh for one issuer.

    The lock spans the network read. A missing identifier can trigger rotation
    before expiry, subject to the same cooldown as an expired set. An expired
    key cannot authorize a request when the refresh fails.

    Attributes:
        url: Configured source of verification keys.
        ttl: Key set lifetime in seconds.
        refresh_interval: Minimum interval between fetch starts in seconds.
        keys: Eligible signing entries indexed by issuer key identifier.
        expires: Monotonic deadline for the set.
        next_refresh: Earliest monotonic time for another network request.
        lock: Thread lock protecting the mapping and both deadlines.
    """

    def __init__(
        self, url: str, ttl: float = 600, refresh_interval: float = 10
    ) -> None:
        """Initialize an empty key set eligible for an immediate refresh.

        Args:
            url: Trusted issuer key-set endpoint.
            ttl: Seconds a successfully loaded set remains usable.
            refresh_interval: Minimum seconds between fetch starts.
        """
        self.url = url
        self.ttl = ttl
        self.refresh_interval = refresh_interval
        self.keys: dict[str, dict[str, object]] = {}
        self.expires = 0.0
        self.next_refresh = 0.0
        self.lock = threading.Lock()

    def key(
        self, kid: str, algorithm: str
    ) -> rsa.RSAPublicKey | ec.EllipticCurvePublicKey:
        """Resolve a public key compatible with the approved algorithm.

        A refresh follows no redirects. A failed fetch consumes the refresh
        opportunity without replacing previously loaded entries.

        Args:
            kid: Identifier from the candidate signature header.
            algorithm: Already permitted RS256 or ES256 algorithm.

        Returns:
            RSA or elliptic-curve verification key decoded by PyJWT.

        Raises:
            InvalidToken: Refresh suppressed or unavailable, unknown identifier
                or incompatible algorithm or key family.
            jwt.PyJWTError: PyJWT cannot construct the selected key.
        """
        with self.lock:
            now = time.monotonic()
            if now >= self.expires or kid not in self.keys:
                if now < self.next_refresh:
                    raise InvalidToken("jwks_refresh_limited")
                # Failed requests also consume the refresh budget.
                self.next_refresh = now + self.refresh_interval
                try:
                    with requests.get(
                        self.url,
                        timeout=(2, 3),
                        allow_redirects=False,
                        stream=True,
                    ) as response:
                        response.raise_for_status()
                        raw = bytearray()
                        for chunk in response.iter_content(chunk_size=4096):
                            raw.extend(chunk)
                            if len(raw) > 65536:
                                raise ValueError("JWKS too large")
                        document = json.loads(raw)
                    entries = document["keys"]
                    if not isinstance(entries, list) or len(entries) > 32:
                        raise ValueError("Invalid key set")
                    keys = {
                        item["kid"]: item
                        for item in entries
                        if isinstance(item, dict)
                        and isinstance(item.get("kid"), str)
                        and item.get("kty") in {"RSA", "EC"}
                        and item.get("use", "sig") == "sig"
                        and "verify" in item.get("key_ops", ["verify"])
                    }
                    self.keys = keys
                    self.expires = now + self.ttl
                except (
                    requests.RequestException,
                    ValueError,
                    KeyError,
                    TypeError,
                ):
                    raise InvalidToken("jwks_unavailable") from None
            entry = self.keys.get(kid)
            if entry is None:
                raise InvalidToken("unknown_kid")
            if entry.get("alg", algorithm) != algorithm:
                raise InvalidToken("algorithm")
            if entry.get("kty") != {"RS256": "RSA", "ES256": "EC"}[algorithm]:
                raise InvalidToken("algorithm")
            return jwt.PyJWK.from_dict(entry, algorithm=algorithm).key


@lru_cache(maxsize=4)
def jwks_cache(url: str, ttl: float, interval: float) -> JWKSCache:
    """Reuse a bounded process cache for an issuer and refresh policy.

    Args:
        url: Trusted key source.
        ttl: Seconds until the loaded set expires.
        interval: Seconds between allowed refresh attempts.

    Returns:
        A cache shared by calls with the same arguments while resident.
    """
    return JWKSCache(url, ttl, interval)


_local_key_lock = threading.Lock()
_local_signing_key: rsa.RSAPrivateKey | None = None


def local_key() -> rsa.RSAPrivateKey:
    # Unlike lru_cache alone, this cannot generate different keys concurrently.
    # Local demo only: restarting this single API process invalidates its
    # tokens.
    """Initialize the process signing key once under a thread lock.

    Returns:
        The local login key shared by signing and verification. Restarting
        the process loses the key and invalidates earlier local sessions.
    """
    global _local_signing_key
    with _local_key_lock:
        if _local_signing_key is None:
            _local_signing_key = rsa.generate_private_key(
                public_exponent=65537, key_size=2048
            )
        return _local_signing_key


# Provider-specific claims can contain arbitrary nested JSON values.
def verify_token(token: str) -> dict[str, Any]:
    """Validate the signature, identity and time claims for a human session.

    The unverified header selects only among configured algorithms. Hosted
    symmetric verification requires explicit legacy configuration. Local
    verification uses the public half of the process key.

    Args:
        token: Encoded bearer credential supplied by the request layer.

    Returns:
        Verified claims with a canonical UUID subject. Role and membership
        decisions still require the account lookup.

    Raises:
        InvalidToken: Disabled mode, invalid signature or claims, anonymous
            session, expiration or failure to obtain a suitable key.
    """
    key: str | rsa.RSAPublicKey | ec.EllipticCurvePublicKey
    try:
        if len(token) > 16384:
            raise InvalidToken()
        header = jwt.get_unverified_header(token)
        algorithm = header.get("alg")
        if settings.AUTH_MODE == "local":
            key = local_key().public_key()
            issuer, audience, algorithms = (
                "relaymark-local",
                "relaymark-demo",
                ["RS256"],
            )
        elif settings.AUTH_MODE == "supabase":
            issuer = settings.SUPABASE_URL.rstrip("/") + "/auth/v1"
            audience = settings.SUPABASE_JWT_AUDIENCE
            algorithms = list(settings.SUPABASE_JWT_ALGORITHMS)
            if algorithm == "HS256" and settings.SUPABASE_LEGACY_JWT_SECRET:
                key = settings.SUPABASE_LEGACY_JWT_SECRET
                algorithms = ["HS256"]
            else:
                if algorithm not in algorithms:
                    raise InvalidToken("algorithm")
                kid = header.get("kid")
                if not isinstance(kid, str) or not 1 <= len(kid) <= 256:
                    raise InvalidToken("unknown_kid")
                key = jwks_cache(
                    issuer + "/.well-known/jwks.json",
                    settings.JWKS_CACHE_TTL,
                    settings.JWKS_REFRESH_INTERVAL,
                ).key(kid, algorithm)
        else:
            raise InvalidToken("mode")
        claims = jwt.decode(
            token,
            key,
            algorithms=algorithms,
            issuer=issuer,
            audience=audience,
            options={"require": ["exp", "iss", "aud", "sub"]},
        )
        if claims.get("is_anonymous") is True:
            raise InvalidToken("anonymous_session")
        claims["sub"] = str(UUID(claims["sub"]))
        return claims
    except InvalidToken:
        raise
    except jwt.ExpiredSignatureError:
        raise InvalidToken("expired") from None
    except (jwt.PyJWTError, ValueError, TypeError, AttributeError):
        raise InvalidToken() from None

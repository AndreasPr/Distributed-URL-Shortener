"""Recognize textual risk indicators in URL components.

These deterministic checks neither resolve hosts nor fetch pages.
They supply evidence to the scorer. No single match establishes intent.
"""

import base64
import binascii
from collections import Counter
import ipaddress
import math
import re
import unicodedata
from urllib.parse import parse_qsl
from urllib.parse import unquote
from urllib.parse import urlsplit

BRANDS = frozenset(
    {"paypal", "google", "microsoft", "apple", "amazon", "facebook"}
)
SHORTENERS = frozenset(
    {"bit.ly", "tinyurl.com", "t.co", "is.gd", "ow.ly", "buff.ly"}
)
# Deliberately small confusable skeleton, not a complete Unicode
# security library.
CONFUSABLES = str.maketrans(
    dict(zip("аеросхуіјӏΑΒΕΖΗΙΚΜΝΟΡΤΥΧ", "aepocxyijlABEZHIKMNOPTYX"))
)


def unicode_host(host: str) -> str:
    """Decode an ASCII host with IDNA, retaining the input on Unicode errors."""
    try:
        return host.encode("ascii").decode("idna")
    except UnicodeError:
        return host


def ip_literal(host: str) -> bool:
    """Recognize an IPv4 or IPv6 address with optional enclosing brackets."""
    try:
        ipaddress.ip_address(host.strip("[]"))
        return True
    except ValueError:
        return False


def punycode(host: str) -> bool:
    """Detect an encoded label prefix without requiring a valid IDNA name."""
    return any(label.lower().startswith("xn--") for label in host.split("."))


def mixed_script(host: str) -> bool:
    """Check the decoded host for multiple supported writing systems.

    Args:
        host: Hostname whose labels are considered together.

    Returns:
        True when character names identify more than one tracked script.
        Legitimate multilingual names can also match.
    """
    scripts = {
        s
        for c in unicode_host(host)
        for s in ("LATIN", "CYRILLIC", "GREEK")
        if s in unicodedata.name(c, "")
    }
    return len(scripts) > 1


def homoglyph(host: str) -> bool:
    """Check decoded characters against the limited confusable mapping."""
    value = unicode_host(host)
    return value.translate(CONFUSABLES) != value


def brand_subdomain(subdomain: str, domain_label: str) -> bool:
    """Look for a known brand outside the registered domain label.

    Args:
        subdomain: Labels to inspect as separate name tokens.
        domain_label: Registered label used to distinguish brand domains.

    Returns:
        Whether a brand token occurs under a label outside the brand set.
    """
    tokens = set(re.split(r"[.\-_]", unicode_host(subdomain).lower()))
    return bool(tokens & BRANDS) and domain_label.lower() not in BRANDS


def excessive_subdomains(subdomain: str) -> bool:
    """Flag unusually deep hostnames using nonempty subdomain labels."""
    return len([s for s in subdomain.split(".") if s]) >= 4


def entropy(label: str) -> float:
    """Measure character diversity in a host label.

    Args:
        label: Text whose character frequencies are counted in lowercase.

    Returns:
        Shannon entropy in bits per character, or zero for an empty label.
    """
    if not label:
        return 0.0
    return -sum(
        (n / len(label)) * math.log2(n / len(label))
        for n in Counter(label.lower()).values()
    )


def random_label(host: str) -> bool:
    """Look for hostname labels resembling generated identifiers.

    Args:
        host: Hostname to inspect without a trailing root dot.

    Returns:
        Whether any candidate matches the lexical patterns. Generated names
        on legitimate infrastructure can also match.
    """
    for label in host.lower().rstrip(".").split(".")[:-1]:
        if label.startswith("xn--"):
            continue
        if (
            len(label) >= 12
            and re.fullmatch(r"[a-f0-9]+", label)
            and any(c.isdigit() for c in label)
            and any(c.isalpha() for c in label)
        ):
            return True
        if (
            len(label) >= 16
            and entropy(label) >= 3.5
            and any(c.isdigit() for c in label)
            and any(c.isalpha() for c in label)
        ):
            return True
    return False


def shortener_chain(domain: str, path: str, query: str) -> bool:
    # A shortener host is only a risk signal, not proof of a resolved chain.
    """Identify possible shortening chains from text alone.

    Args:
        domain: Registrable domain of the outer destination.
        path: Path text that may include a nested URL.
        query: Query text to inspect alongside the path.

    Returns:
        True for a recognized shortener domain or nested host. Malformed
        nested candidates are skipped. No redirect is followed.
    """
    if domain in SHORTENERS:
        return True
    # Recognize explicit nested URLs without following or fetching them.
    for value in re.findall(
        r'https?://[^\s<>"\']+', unquote(path + "?" + query)
    ):
        try:
            if (urlsplit(value).hostname or "").lower().rstrip(
                "."
            ) in SHORTENERS:
                return True
        except ValueError:
            continue
    return False


def base64_query(query: str) -> bool:
    """Check query values for substantial encoded content.

    Args:
        query: Query component without the leading question mark.

    Returns:
        Whether a candidate decodes to a qualifying byte sequence. The
        decoded content is discarded without interpretation.
    """
    if len(query) < 128:
        return False
    for _, value in parse_qsl(query, keep_blank_values=True):
        if len(value) < 64 or not re.fullmatch(
            r"[A-Za-z0-9+/_-]+={0,2}", value
        ):
            continue
        try:
            decoded = base64.b64decode(
                value + "=" * (-len(value) % 4), altchars=b"-_", validate=True
            )
            if len(decoded) >= 32:
                return True
        except (ValueError, binascii.Error):
            continue
    return False


def suspicious_tld(host: str, tlds: frozenset[str]) -> bool:
    """Check the final hostname label against the supplied suffix set."""
    return host.lower().rstrip(".").rsplit(".", 1)[-1] in tlds


def credential_path(path: str) -> bool:
    """Recognize account-related words in decoded path text."""
    return bool(
        re.search(
            r"(?:^|[^a-z])(login|verify|secure|update)(?:$|[^a-z])",
            unquote(path).lower(),
        )
    )

"""Validate local CSV rows and select reproducible holdouts.

Grouping here uses complete normalized hostnames. The separate recall
protocol extends those groups to registered domains.
"""

import csv
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import random
from urllib.parse import urlsplit


@dataclass(frozen=True)
class Example:
    """Represent one labelled input before any classifier sees it.

    Attributes:
        url: Original input text retained for exact deduplication.
        label: Reference class, benign or malicious for validated rows.
    """

    url: str
    label: str

    @property
    def group(self) -> str:
        """Return the normalized ASCII host without a trailing dot."""
        return (
            (urlsplit(self.url).hostname or "")
            .encode("idna")
            .decode()
            .lower()
            .rstrip(".")
        )


def load(paths: list[Path]) -> list[Example]:
    """Merge labelled CSVs and collapse exact URL duplicates.

    Args:
        paths: Local files with ordered url and label columns, read in sorted
            path order.

    Returns:
        Distinct examples sorted by original URL and label. Invalid row
        diagnostics omit the submitted URL.

    Raises:
        ValueError: Headers, URL syntax, labels or duplicate labels conflict,
            or no rows were loaded.
        OSError: A file could not be opened or read.
    """
    rows: dict[str, Example] = {}
    for path in sorted(paths):
        with path.open(newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames != ["url", "label"]:
                raise ValueError(f"Expected url,label columns in {path.name}")
            for number, row in enumerate(reader, 2):
                # Errors expose row numbers, never public URLs or tokens.
                try:
                    url, label = row["url"], row["label"]
                    parsed = urlsplit(url)
                    if (
                        set(row) != {"url", "label"}
                        or not url
                        or url != url.strip()
                        or label not in {"benign", "malicious"}
                        or len(url) > 2048
                        or parsed.scheme not in {"http", "https"}
                        or not parsed.hostname
                        or parsed.username
                        or parsed.password
                        or any(ord(c) < 32 for c in url)
                    ):
                        raise ValueError
                    example = Example(url, label)
                    _ = example.group
                    if url in rows and rows[url].label != label:
                        raise ValueError
                    rows[url] = example
                except (TypeError, ValueError, UnicodeError):
                    raise ValueError(
                        f"Invalid or conflicting row {number} in {path.name}"
                    ) from None
    if not rows:
        raise ValueError("No labeled CSV examples found")
    return sorted(rows.values(), key=lambda row: (row.url, row.label))


def fingerprint(rows: list[Example]) -> str:
    """Hash the sorted URL and label pairs independently of input order.

    Args:
        rows: Dataset or selected subset, including any repeated pairs.

    Returns:
        Hexadecimal SHA-256 digest of the JSON representation.
    """
    payload = json.dumps(
        sorted((r.url, r.label) for r in rows), ensure_ascii=True
    )
    return hashlib.sha256(payload.encode()).hexdigest()


def split(
    rows: list[Example], seed: int, dev_fraction: float
) -> dict[str, list[Example]]:
    """Assign whole hosts to development or held-out evaluation.

    Args:
        rows: Examples whose original order is retained within each split.
        seed: Seed for a local shuffle of sorted host keys.
        dev_fraction: Target proportion of hosts, which can differ from the
            proportion of examples.

    Returns:
        Nonempty dev and test lists with disjoint host sets.

    Raises:
        ValueError: The fraction is outside the open unit interval or fewer
            than two hosts are available.
    """
    if not 0 < dev_fraction < 1:
        raise ValueError("dev_fraction must be between zero and one")
    groups = sorted({r.group for r in rows})
    if len(groups) < 2:
        raise ValueError(
            "At least two distinct hosts are required for a holdout"
        )
    random.Random(seed).shuffle(groups)
    size = max(1, min(len(groups) - 1, int(len(groups) * dev_fraction)))
    dev = set(groups[:size])
    return {
        "dev": [r for r in rows if r.group in dev],
        "test": [r for r in rows if r.group not in dev],
    }


def select(rows: list[Example], seed: int, limit: int) -> list[Example]:
    """Sample within an existing split without changing its membership.

    Args:
        rows: Eligible examples sorted by URL before shuffling.
        seed: Local shuffle seed independent of global random state.
        limit: Maximum sample size, zero for the full shuffled list.

    Returns:
        The selected prefix of the shuffled copy.

    Raises:
        ValueError: A negative sample size was requested.
    """
    if limit < 0:
        raise ValueError("limit must be nonnegative (zero means all)")
    chosen = sorted(rows, key=lambda r: r.url)
    random.Random(seed).shuffle(chosen)
    return chosen[:limit] if limit else chosen

"""Prepare hashed splits, freeze dev-only policy, then evaluate once offline."""

# Keep the CLI description stable. This module checks the freeze and
# owns split membership, while the application owns the scoring rules.
import argparse
import hashlib
import json
from pathlib import Path
import random
from typing import Any
from typing import TypedDict

from app.abuse.classifier import Classifier
from app.abuse.heuristics import analyze
from app.abuse.heuristics import extract
from app.abuse.heuristics import WEIGHTS
from eval.abuse.legacy import analyze as legacy_analyze
from eval.abuse.loader import Example
from eval.abuse.loader import fingerprint
from eval.abuse.loader import load
from eval.abuse.loader import split
from eval.abuse.metrics import summarize
from eval.abuse.run import measure
from eval.abuse.run import TrackedProvider

ROOT = Path(__file__).resolve().parents[2]
DEFAULT = ROOT / "eval/splits"


def row_id(row: Example) -> str:
    """Identify an example by hashing both its URL and its reference label."""
    return fingerprint([row])


def group(row: Example) -> str:
    """Group sibling hosts by registered domain including private suffixes."""
    parts = extract(row.group)
    return parts.top_domain_under_public_suffix or row.group


def partition(rows: list[Example], seed: int = 42) -> dict[str, list[Example]]:
    # Never move any previously reported test host into tuning data.
    """Reserve historical test domains before splitting the remainder.

    Args:
        rows: Complete labelled dataset used for the previous host split.
        seed: Shuffle seed for the remaining domains. Historical membership
            always uses the original fixed seed.

    Returns:
        Train, development and test lists in input order. The test set includes
        all siblings of previously held-out hosts.

    Raises:
        ValueError: Too few hosts or remaining domains for disjoint splits.
    """
    historical = split(rows, 42, 0.7)["test"]
    test_groups = {group(row) for row in historical}
    remaining = sorted({group(row) for row in rows} - test_groups)
    if len(remaining) < 2:
        raise ValueError("Need at least two remaining registered domains")
    random.Random(seed).shuffle(remaining)
    size = max(1, min(len(remaining) - 1, int(len(remaining) * 0.7)))
    train_groups = set(remaining[:size])
    return {
        "train": [r for r in rows if group(r) in train_groups],
        "dev": [r for r in rows if group(r) not in test_groups | train_groups],
        "test": [r for r in rows if group(r) in test_groups],
    }


def write_once(path: Path, data: dict[str, object]) -> None:
    """Create a JSON artifact without replacing earlier evidence.

    Args:
        path: New file whose parent directories may be created.
        data: JSON fields written with sorted keys and finite numbers.

    Raises:
        FileExistsError: The target already exists.
        OSError: Directory creation or writing failed.
        ValueError: Encoding encountered a nonfinite number. A failed write may
            leave a partial file.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as handle:
        handle.write(
            json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n"
        )


def source_hash() -> str:
    """Fingerprint the exact scorer sources used to check a frozen policy.

    Returns:
        SHA-256 of four abuse modules and the suffix list in fixed order.
        Evaluation code is outside this digest.

    Raises:
        OSError: A scorer input could not be read.
    """
    files = [
        "app/abuse/features.py",
        "app/abuse/heuristics.py",
        "app/abuse/classifier.py",
        "app/abuse/schemas.py",
        "app/abuse/suspicious_tlds.txt",
    ]
    return hashlib.sha256(
        b"".join((ROOT / f).read_bytes() for f in files)
    ).hexdigest()


def prepare(rows: list[Example], directory: Path, seed: int) -> None:
    """Write split identifiers and class counts without storing raw URLs.

    Args:
        rows: Full validated dataset to fingerprint and partition.
        directory: Parent of the new manifest.json.
        seed: Shuffle seed for train and development domains.

    Raises:
        ValueError: The data cannot form disjoint partitions.
        FileExistsError: A manifest already exists.
        OSError: The manifest could not be written.
    """
    partitions = partition(rows, seed)
    manifest = {
        "version": 1,
        "seed": seed,
        "dataset_sha256": fingerprint(rows),
        "grouping": (
            "registered domain including private PSL; "
            "historical test closure"
        ),
        "historical_test_ids": sorted(
            row_id(r) for r in split(rows, 42, 0.7)["test"]
        ),
        "splits": {
            k: sorted(row_id(r) for r in v) for k, v in partitions.items()
        },
        "counts": {
            k: {
                label: sum(r.label == label for r in v)
                for label in ("benign", "malicious")
            }
            for k, v in partitions.items()
        },
        "warning": (
            "Reused, previously reported snapshot; "
            "not a fresh independent test."
        ),
    }
    write_once(directory / "manifest.json", manifest)


def read_partition(
    rows: list[Example], directory: Path, name: str
) -> list[Example]:
    """Validate the manifest before resolving one split in recorded order.

    Args:
        rows: Complete dataset used to reconstruct example identifiers.
        directory: Location of manifest.json.
        name: Requested train, dev or test partition.

    Returns:
        Rows matching the saved identifiers in manifest order.

    Raises:
        ValueError: Invalid JSON, changed data, overlapping domains, invalid
            membership or leaked historical examples.
        KeyError: A required field or requested split is missing.
        OSError: The manifest could not be read.
    """
    manifest = json.loads((directory / "manifest.json").read_text())
    if manifest["dataset_sha256"] != fingerprint(rows):
        raise ValueError("Dataset fingerprint changed")
    lookup = {row_id(r): r for r in rows}
    ids = [x for values in manifest["splits"].values() for x in values]
    if len(ids) != len(set(ids)) or set(ids) != set(lookup):
        raise ValueError("Split membership is incomplete or overlapping")
    groups = [
        {group(lookup[x]) for x in values}
        for values in manifest["splits"].values()
    ]
    if any(a & b for i, a in enumerate(groups) for b in groups[i + 1 :]):
        raise ValueError("Registered domains overlap")
    if not set(manifest["historical_test_ids"]) <= set(
        manifest["splits"]["test"]
    ):
        raise ValueError("Historical test data moved into tuning partitions")
    return [lookup[x] for x in manifest["splits"][name]]


# Metric names select numbers or nested JSON objects during tuning.
def scored(
    rows: list[Example], scores: list[float], low: float, high: float
) -> dict[str, Any]:
    """Evaluate previously computed scores without reporting fake timings.

    Args:
        rows: Reference examples in score order.
        scores: One lexical score per example.
        low: Lower edge of the review region.
        high: Lower edge of the blocking region for scores above review entry.

    Returns:
        Detection and block metrics with both latency fields unset.

    Raises:
        ValueError: Row and score counts disagree.
    """
    verdicts = [
        "clean" if s < low else "malicious" if s >= high else "suspicious"
        for s in scores
    ]
    result = summarize([r.label for r in rows], verdicts, [0.0] * len(rows))
    result["median_latency_ms"] = result["p95_latency_ms"] = None
    return result


class Candidate(TypedDict):
    """Pair a development policy with its measured outcomes.

    Attributes:
        gray_low: Candidate entry point for review.
        metrics: Development summary used for screening and tie breaking.
    """

    gray_low: float
    # Candidate JSON mixes scalar rates and nested confusion counts.
    metrics: dict


def tune(dev: list[Example]) -> dict[str, object]:
    """Choose a review policy and a separate block boundary on dev only.

    Rank feasible candidates by detection F1, recall and review boundary.
    Select the first tested blocking boundary without benign blocks.

    Args:
        dev: Development rows containing both classes.

    Returns:
        Chosen boundaries, candidates, weights, metrics and a development
        fingerprint. This function writes no files.

    Raises:
        ValueError: A class is absent or no candidate meets the constraints.
        StopIteration: Every tested blocking boundary blocks a benign row.
    """
    if {r.label for r in dev} != {"benign", "malicious"}:
        raise ValueError("Development data must contain both labels")
    scores = [analyze(r.url).score for r in dev]
    # Predeclared grid/objective: maximize detection F1 with FPR <= 5% and
    # precision >= 90%; ties prefer recall, then the higher review threshold.
    candidates: list[Candidate] = []
    for low in (0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40):
        metric = scored(dev, scores, low, 1.0)
        candidates.append({"gray_low": low, "metrics": metric})
    feasible = [
        c
        for c in candidates
        if (c["metrics"]["precision"] or 0) >= 0.90
        and c["metrics"]["false_positive_rate"] <= 0.05
    ]
    if not feasible:
        raise ValueError(
            "No dev policy satisfies predeclared precision/FPR constraints"
        )
    chosen = max(
        feasible,
        key=lambda c: (
            c["metrics"]["f1"],
            c["metrics"]["recall"],
            c["gray_low"],
        ),
    )
    # Auto-block threshold selected separately: no benign blocks on dev.
    high = next(
        h
        for h in (0.65, 0.75, 0.85, 1.0)
        if not scored(dev, scores, chosen["gray_low"], h)["blocked_benign"]
    )
    return {
        "gray_low": chosen["gray_low"],
        "gray_high": high,
        "input_limit": 512,
        "candidates": candidates,
        "dev_metrics": scored(dev, scores, chosen["gray_low"], high),
        "weights": WEIGHTS,
        "dev_sha256": fingerprint(dev),
    }


def freeze(rows: list[Example], directory: Path) -> None:
    # Only this partition is scored here; train is reserved for future
    # weight fitting.
    """Bind the development decision to the manifest and scorer bytes.

    Args:
        rows: Complete dataset for membership checks. Only dev is scored.
        directory: Directory containing manifest.json and receiving
            policy.json.

    Raises:
        ValueError: Split validation or tuning failed.
        FileExistsError: A policy already exists.
        OSError: A required input or the output could not be accessed.
    """
    policy = tune(read_partition(rows, directory, "dev"))
    policy["source_sha256"] = source_hash()
    policy["manifest_sha256"] = hashlib.sha256(
        (directory / "manifest.json").read_bytes()
    ).hexdigest()
    write_once(directory / "policy.json", policy)


def evaluate_test(rows: list[Example], directory: Path) -> dict[str, object]:
    """Compare frozen and historical decisions on the reused holdout.

    Run only after tuning. The CLI guards against reusing an existing test
    report. This function checks the freeze but does not itself enforce a
    single invocation or write results.

    Args:
        rows: Full dataset matching the split fingerprint.
        directory: Directory holding the manifest and frozen policy.

    Returns:
        Paired summaries, hashes and a timed combined run with the constant
        fake provider. Historical rows are reused evidence.

    Raises:
        ValueError: Scorer, manifest or data verification failed.
        KeyError: Required policy or manifest fields are missing.
        OSError: A frozen input could not be read.
    """
    policy = json.loads((directory / "policy.json").read_text())
    if policy["source_sha256"] != source_hash():
        raise ValueError("Scorer changed after policy freeze")
    if (
        policy["manifest_sha256"]
        != hashlib.sha256(
            (directory / "manifest.json").read_bytes()
        ).hexdigest()
    ):
        raise ValueError("Splits changed after policy freeze")
    test = read_partition(rows, directory, "test")
    tracker = TrackedProvider("fake")
    classifier = Classifier(
        lambda: tracker,
        variant="combined",
        use_cache=False,
        gray_low=policy["gray_low"],
        gray_high=policy["gray_high"],
    )
    baseline = scored(
        test, [legacy_analyze(r.url).score for r in test], 0.15, 0.65
    )
    old_ids = set(
        json.loads((directory / "manifest.json").read_text())[
            "historical_test_ids"
        ]
    )
    historical = [r for r in test if row_id(r) in old_ids]
    historical_pair = {
        "baseline": scored(
            historical,
            [legacy_analyze(r.url).score for r in historical],
            0.15,
            0.65,
        ),
        "current": scored(
            historical,
            [analyze(r.url).score for r in historical],
            policy["gray_low"],
            policy["gray_high"],
        ),
    }
    current = measure(test, classifier, tracker)
    return {
        "dataset_sha256": fingerprint(rows),
        "test_sha256": fingerprint(test),
        "policy_sha256": hashlib.sha256(
            (directory / "policy.json").read_bytes()
        ).hexdigest(),
        "source_sha256": source_hash(),
        "baseline": baseline,
        "historical_61_comparison": historical_pair,
        "combined_fake": current,
        "heuristics": scored(
            test,
            [analyze(r.url).score for r in test],
            policy["gray_low"],
            policy["gray_high"],
        ),
        "warning": (
            "Paired reused holdout, not fresh validation. "
            "Scored summaries have no latency measurement; "
            "use combined_fake timings."
        ),
    }


def main() -> None:
    """Run one recall phase and preserve earlier evaluation evidence.

    Preparation writes manifest.json and tuning writes policy.json. Evaluate
    the test split once, saving test-results.json and printing the result.

    Raises:
        FileExistsError: A requested output already exists.
        ValueError: Dataset, freeze or policy validation failed.
        OSError: A required input or result path is inaccessible.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["prepare", "tune", "test"])
    parser.add_argument(
        "--data-dir", type=Path, default=ROOT / "eval/abuse/data/local/public"
    )
    parser.add_argument("--splits-dir", type=Path, default=DEFAULT)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    rows = load(list(args.data_dir.glob("*.csv")))
    if args.phase == "prepare":
        prepare(rows, args.splits_dir, args.seed)
    elif args.phase == "tune":
        freeze(rows, args.splits_dir)
    else:
        if (args.splits_dir / "test-results.json").exists():
            raise FileExistsError("Test report already exists; preserve it")
        result = evaluate_test(rows, args.splits_dir)
        write_once(args.splits_dir / "test-results.json", result)
        print(json.dumps(result, indent=2))
    print(f"{args.phase}: complete; output={args.splits_dir}")


if __name__ == "__main__":
    main()

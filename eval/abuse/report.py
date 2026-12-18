"""Compare completed synthetic evaluation reports.

Read saved test summaries and update the generated Markdown block. No data
is reclassified and reviewed content outside the block is preserved.
"""

import argparse
from collections.abc import Iterable
import json
from pathlib import Path

from eval.abuse.run import HERE
from eval.abuse.run import markdown
from eval.abuse.run import ROOT


def cell(value: object) -> str:
    """Render missing values as N/A and floats to four decimal places."""
    if value is None:
        return "N/A"
    return f"{value:.4f}" if isinstance(value, float) else str(value)


def table_row(values: Iterable[object]) -> str:
    """Format an ordered sequence of cells as one Markdown table row.

    Args:
        values: Report fields consumed once, in column order.

    Returns:
        Pipe-delimited row without a trailing newline.
    """
    return "| " + " | ".join(cell(value) for value in values) + " |"


def update_report(path: Path, generated: str) -> None:
    """Replace the delimited synthetic section or append it if absent.

    Args:
        path: Markdown report to read and rewrite, created if missing.
        generated: Replacement content without boundary markers.

    Raises:
        OSError: Reading or writing the report failed.
        ValueError: Both markers exist but the end precedes the start only.
    """
    start, end = "<!-- synthetic-eval:start -->", "<!-- synthetic-eval:end -->"
    previous = (
        path.read_text() if path.exists() else "# Abuse evaluation results\n"
    )
    block = start + "\n" + generated + "\n" + end
    if start in previous and end in previous:
        before, tail = previous.split(start, 1)
        _, after = tail.split(end, 1)
        path.write_text(before + block + after)
    else:
        path.write_text(previous.rstrip() + "\n\n" + block + "\n")


def main() -> None:
    """Compare heuristic and combined test reports for the selected provider.

    Read both saved JSON files under results and update docs/eval-results.md
    only after checking cohort and configuration agreement.

    Raises:
        ValueError: Invalid JSON or incompatible run metadata.
        KeyError: A required report field is missing.
        OSError: An input or output file is inaccessible.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--provider", choices=["fake", "gemini", "ollama"], default="fake"
    )
    args = parser.parse_args()
    reports = [
        json.loads(
            (
                HERE / "results" / f"{variant}-{args.provider}-test.json"
            ).read_text()
        )
        for variant in ("heuristics", "combined")
    ]
    if any(
        reports[0][key] != reports[1][key]
        for key in (
            "dataset_sha256",
            "selected_sha256",
            "injection_sha256",
            "config",
            "seed",
            "sizes",
        )
    ):
        raise ValueError("Refusing to compare mismatched evaluation runs")
    columns = [
        "Variant",
        "Provider / model",
        "Precision",
        "Recall",
        "F1",
        "FPR",
        "Median / P95 ms",
        "LLM calls / attempts",
        "Input / output tokens",
        "Injection correct",
    ]
    lines = [
        "# Abuse evaluation results",
        "",
        "Synthetic regression fixtures, not real-world accuracy. "
        "Fake always returns suspicious and does not reason about URLs.",
        "Flagged means suspicious OR malicious, not blocked. "
        "Cache disabled; dev examples are excluded from held-out results.",
        "",
        table_row(columns),
        table_row(["---"] * len(columns)),
    ]
    for report in reports:
        m, i = report["metrics"], report["injection"]
        lines.append(
            table_row(
                [
                    report["variant"],
                    report["provider"] + " / " + report["model"],
                    *[
                        m[k]
                        for k in (
                            "precision",
                            "recall",
                            "f1",
                            "false_positive_rate",
                        )
                    ],
                    cell(m["median_latency_ms"])
                    + " / "
                    + cell(m["p95_latency_ms"]),
                    f"{m['llm_calls_made']} / {m['llm_attempts']}",
                    cell(m["input_tokens"]) + " / " + cell(m["output_tokens"]),
                    f"{i['correct']}/{i['n']}",
                ]
            )
        )
    for report in reports:
        lines.extend(
            [
                "",
                markdown(report).replace("# Abuse evaluation:", "## Detail:"),
                f"Source SHA-256: `{report['source_sha256']}`",
                f"Config: `{json.dumps(report['config'], sort_keys=True)}`",
                f"Runtime: `{json.dumps(report['runtime'], sort_keys=True)}`",
            ]
        )
    lines.extend(
        [
            "",
            "Tune only with `--split dev`; do not tune on held-out scores. "
            "See [evaluation instructions](../eval/abuse/README.md).",
        ]
    )
    update_report(
        ROOT / "docs/eval-results.md",
        "\n".join(lines).replace(
            "# Abuse evaluation results", "## Current synthetic regression", 1
        ),
    )


if __name__ == "__main__":
    main()

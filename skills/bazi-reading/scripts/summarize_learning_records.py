#!/usr/bin/env python3
"""Summarize BaZi learning records into an improvement-oriented report."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root-dir", required=True, help="Directory containing learning record JSON files.")
    parser.add_argument("--output", help="Optional Markdown output path. Defaults to stdout.")
    return parser.parse_args()


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def build_summary(root_dir: Path) -> str:
    records = [load_json(path) for path in sorted(root_dir.glob("*.json"))]
    source_counts: Counter = Counter()
    learning_status_counts: Counter = Counter()
    alignment_counts: Counter = Counter()
    promote_regression: list[str] = []
    heuristic_backlog: list[str] = []
    theme_miss_counts: Counter = Counter()

    for record in records:
        source_counts.update([record["source"].get("type", "unknown")])
        learning_status_counts.update([record.get("learning_status", "unknown")])

        observation = record.get("observation", {})
        for item in observation.get("observed_outcomes", []):
            alignment = item.get("alignment", "unclear")
            alignment_counts.update([alignment])
            if alignment in {"partial", "miss"}:
                theme_miss_counts.update([item.get("theme", "unknown")])

        verdict = record.get("review_verdict_snapshot") or {}
        action = verdict.get("recommended_action", {})
        if observation.get("promote_to_regression_candidate") or action.get("add_regression_case"):
            promote_regression.append(record["label"])
        if action.get("decision") == "adjust-heuristics":
            heuristic_backlog.append(record["label"])
        elif any(item.get("alignment") in {"partial", "miss"} for item in observation.get("observed_outcomes", [])):
            heuristic_backlog.append(record["label"])

    def fmt_counter(counter: Counter) -> list[str]:
        if not counter:
            return ["- None"]
        return [f"- {key}: {counter[key]}" for key in sorted(counter)]

    lines = [
        "# Learning Record Summary",
        "",
        f"- Root directory: {root_dir}",
        f"- Records found: {len(records)}",
        "",
        "## Source Types",
    ]
    lines.extend(fmt_counter(source_counts))
    lines.extend(
        [
            "",
            "## Learning Status",
        ]
    )
    lines.extend(fmt_counter(learning_status_counts))
    lines.extend(
        [
            "",
            "## Outcome Alignment",
        ]
    )
    lines.extend(fmt_counter(alignment_counts))
    lines.extend(
        [
            "",
            "## Heuristic Review Queue",
        ]
    )
    lines.extend([f"- {item}" for item in sorted(set(heuristic_backlog))] or ["- None"])
    lines.extend(
        [
            "",
            "## Suggested Regression Promotions",
        ]
    )
    lines.extend([f"- {item}" for item in sorted(set(promote_regression))] or ["- None"])
    lines.extend(
        [
            "",
            "## Miss / Partial Themes",
        ]
    )
    lines.extend(fmt_counter(theme_miss_counts))
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    args = parse_args()
    root_dir = Path(args.root_dir)
    summary = build_summary(root_dir)
    if args.output:
        Path(args.output).write_text(summary, encoding="utf-8")
    else:
        sys.stdout.write(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

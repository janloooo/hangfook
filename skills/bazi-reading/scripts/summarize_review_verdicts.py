#!/usr/bin/env python3
"""Summarize structured review verdicts across review bundles."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root-dir", required=True, help="Directory containing review bundle folders.")
    parser.add_argument("--output", help="Optional Markdown output path. Defaults to stdout.")
    return parser.parse_args()


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def verdict_paths(root_dir: Path) -> list[Path]:
    return sorted(root_dir.glob("*/review-verdict.json"))


def format_counter(counter: Counter) -> list[str]:
    if not counter:
        return ["- None"]
    return [f"- {key}: {counter[key]}" for key in sorted(counter)]


def build_summary(root_dir: Path) -> str:
    paths = verdict_paths(root_dir)
    status_counts: Counter = Counter()
    action_counts: Counter = Counter()
    pending_cases: list[str] = []
    regression_candidates: list[str] = []
    revision_cases: list[str] = []

    lines = [
        "# Review Verdict Summary",
        "",
        f"- Root directory: {root_dir}",
        f"- Verdict files found: {len(paths)}",
        "",
        "## Status Counts",
    ]

    for path in paths:
        verdict = load_json(path)
        status = verdict.get("review_status", "unknown")
        action = verdict.get("recommended_action", {}).get("decision", "unknown")
        status_counts.update([status])
        action_counts.update([action])
        label = verdict.get("label") or verdict.get("case_id") or path.parent.name
        if status == "pending":
            pending_cases.append(label)
        if action == "adjust-heuristics":
            revision_cases.append(label)
        if verdict.get("recommended_action", {}).get("add_regression_case"):
            regression_candidates.append(label)

    lines.extend(format_counter(status_counts))
    lines.extend(
        [
            "",
            "## Action Counts",
        ]
    )
    lines.extend(format_counter(action_counts))
    lines.extend(
        [
            "",
            "## Pending Cases",
        ]
    )
    lines.extend([f"- {item}" for item in sorted(pending_cases)] or ["- None"])
    lines.extend(
        [
            "",
            "## Heuristic Revision Candidates",
        ]
    )
    lines.extend([f"- {item}" for item in sorted(revision_cases)] or ["- None"])
    lines.extend(
        [
            "",
            "## Suggested New Regression Cases",
        ]
    )
    lines.extend([f"- {item}" for item in sorted(regression_candidates)] or ["- None"])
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

#!/usr/bin/env python3
"""Generate automatic improvement proposals from learning records."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root-dir", required=True, help="Directory containing learning record JSON files.")
    parser.add_argument("--output", help="Optional Markdown output path. Defaults to stdout.")
    parser.add_argument("--json-output", help="Optional JSON output path for machine-readable proposals.")
    return parser.parse_args()


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def issue_buckets(record: dict) -> set[str]:
    flags = record.get("normalized_summary", {}).get("quality_flags", {})
    observation = record.get("observation", {})
    themes = {item.get("theme", "unknown") for item in observation.get("observed_outcomes", []) if item.get("alignment") in {"partial", "miss"}}
    buckets: set[str] = set()
    if flags.get("requires_dual_chart"):
        buckets.add("late_zi_boundary")
    if flags.get("requires_solar_time_review"):
        buckets.add("solar_time_boundary")
    if flags.get("near_shichen_boundary"):
        buckets.add("hour_boundary")
    for theme in themes:
        buckets.add(f"theme:{theme}")
    if not buckets:
        buckets.add("general")
    return buckets


def proposal_catalog() -> dict[str, dict]:
    return {
        "late_zi_boundary": {
            "title": "Tighten late-Zi uncertainty handling",
            "suggested_action": "Demote hour-sensitive certainty and highlight alternate-chart differences earlier.",
            "target_files": ["SKILL.md", "scripts/render_report.py", "references/calendar-boundaries.md"],
            "suggested_tests": ["run_casebook.py --case late_zi_dual_chart"],
            "safe_to_auto_apply": False,
        },
        "solar_time_boundary": {
            "title": "Elevate solar-time comparison wording",
            "suggested_action": "Make civil-versus-solar chart differences more prominent before hour-pillar conclusions.",
            "target_files": ["scripts/render_report.py", "references/true-solar-time.md", "references/autonomous-runtime.md"],
            "suggested_tests": ["run_casebook.py --case true_solar_time_boundary"],
            "safe_to_auto_apply": False,
        },
        "hour_boundary": {
            "title": "Reduce confidence near hour-pillar boundaries",
            "suggested_action": "Down-rank hour-sensitive claims when the time sits close to a shichen boundary.",
            "target_files": ["scripts/evaluate_chart.py", "scripts/render_report.py", "references/calendar-boundaries.md"],
            "suggested_tests": ["run_casebook.py"],
            "safe_to_auto_apply": False,
        },
        "theme:career": {
            "title": "Review career-theme interpretation heuristics",
            "suggested_action": "Check whether career claims are too strong relative to the structure candidates and useful-god ordering.",
            "target_files": ["scripts/render_report.py", "references/output-style-and-guardrails.md"],
            "suggested_tests": ["run_review_manifest.py", "summarize_learning_records.py"],
            "safe_to_auto_apply": False,
        },
        "theme:relationships": {
            "title": "Review relationship-theme interpretation heuristics",
            "suggested_action": "Reduce relationship certainty when hour-sensitive or boundary-sensitive charts are involved.",
            "target_files": ["scripts/render_report.py", "references/output-style-and-guardrails.md"],
            "suggested_tests": ["run_review_manifest.py", "run_casebook.py --case true_solar_time_boundary"],
            "safe_to_auto_apply": False,
        },
        "general": {
            "title": "Review general wording and calibration",
            "suggested_action": "Check whether the system is overstating confidence relative to its evidence pack.",
            "target_files": ["scripts/render_report.py", "references/output-style-and-guardrails.md"],
            "suggested_tests": ["run_casebook.py", "summarize_learning_records.py"],
            "safe_to_auto_apply": False,
        },
    }


def build_proposals(root_dir: Path) -> list[dict]:
    catalog = proposal_catalog()
    scores: Counter = Counter()
    supporting_cases: defaultdict[str, list[str]] = defaultdict(list)

    for path in sorted(root_dir.glob("*.json")):
        record = load_json(path)
        alignments = [item.get("alignment") for item in record.get("observation", {}).get("observed_outcomes", [])]
        severity = 2 if "miss" in alignments else 1 if "partial" in alignments else 0
        verdict = record.get("review_verdict_snapshot") or {}
        if (verdict.get("recommended_action") or {}).get("decision") == "adjust-heuristics":
            severity += 1
        if severity == 0:
            continue
        for bucket in issue_buckets(record):
            scores[bucket] += severity
            supporting_cases[bucket].append(record["label"])

    proposals = []
    for bucket, score in scores.most_common():
        item = catalog.get(bucket, catalog["general"])
        proposals.append(
            {
                "id": bucket,
                "title": item["title"],
                "priority_score": score,
                "supporting_cases": sorted(set(supporting_cases[bucket])),
                "suggested_action": item["suggested_action"],
                "target_files": item.get("target_files", []),
                "suggested_tests": item.get("suggested_tests", []),
                "safe_to_auto_apply": item.get("safe_to_auto_apply", False),
            }
        )
    return proposals


def render_markdown(root_dir: Path, proposals: list[dict]) -> str:
    lines = [
        "# Improvement Proposals",
        "",
        f"- Root directory: {root_dir}",
        f"- Proposal count: {len(proposals)}",
        "",
    ]
    if not proposals:
        lines.append("No improvement proposals were generated.")
        lines.append("")
        return "\n".join(lines)
    for proposal in proposals:
        lines.extend(
            [
                f"## {proposal['title']}",
                f"- Proposal id: {proposal['id']}",
                f"- Priority score: {proposal['priority_score']}",
                f"- Suggested action: {proposal['suggested_action']}",
                f"- Supporting cases: {', '.join(proposal['supporting_cases'])}",
                f"- Target files: {', '.join(proposal['target_files']) or 'None'}",
                f"- Suggested tests: {', '.join(proposal['suggested_tests']) or 'None'}",
                f"- Safe to auto-apply: {proposal['safe_to_auto_apply']}",
                "",
            ]
        )
    return "\n".join(lines)


def main() -> int:
    args = parse_args()
    root_dir = Path(args.root_dir)
    proposals = build_proposals(root_dir)
    rendered = render_markdown(root_dir, proposals)
    if args.json_output:
        Path(args.json_output).write_text(json.dumps({"root_dir": str(root_dir), "proposals": proposals}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.output:
        Path(args.output).write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

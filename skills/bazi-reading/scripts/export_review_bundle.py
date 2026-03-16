#!/usr/bin/env python3
"""Export a full review bundle for a single BaZi case."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
NORMALIZE_SCRIPT = SCRIPTS_DIR / "normalize_birth_data.py"
BUILD_SCRIPT = SCRIPTS_DIR / "build_bazi_chart.py"
EVALUATE_SCRIPT = SCRIPTS_DIR / "evaluate_chart.py"
REPORT_SCRIPT = SCRIPTS_DIR / "render_report.py"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Path to a JSON file containing the case payload.")
    parser.add_argument("--output-dir", required=True, help="Directory where the review bundle should be created.")
    parser.add_argument("--label", help="Optional human-readable case label.")
    parser.add_argument("--case-id", help="Optional stable case id used in output naming.")
    parser.add_argument("--source-reference", help="Optional source reference to include in the review template.")
    parser.add_argument(
        "--review-focus",
        action="append",
        default=[],
        help="Optional review focus item. Repeat to add multiple prompts.",
    )
    return parser.parse_args()


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "case"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def run_step(script: Path, input_path: Path, output_path: Path) -> None:
    subprocess.run(
        [sys.executable, str(script), "--input", str(input_path), "--output", str(output_path)],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def build_review_notes(
    *,
    case_id: str,
    label: str,
    source_reference: str | None,
    review_focus: list[str],
    normalized: dict,
    has_chart: bool,
) -> str:
    focus_lines = review_focus or [
        "Check whether the boundary warnings are sufficient.",
        "Check whether the structure candidates feel plausible under Zi Ping logic.",
        "Check whether the useful-god candidates are too strong or too weak.",
        "Check whether the briefing separates fact, interpretation, and uncertainty.",
    ]
    summary = normalized["normalized"]
    flags = normalized["quality_flags"]
    lines = [
        f"# Review Notes: {label}",
        "",
        f"- Case ID: {case_id}",
        f"- Source reference: {source_reference or 'Add source or reviewer context here.'}",
        f"- Workflow state: {normalized['workflow_state']}",
        f"- Birthplace: {summary.get('birthplace') or 'Not provided'}",
        f"- Local datetime: {summary.get('local_datetime') or 'Not provided'}",
        f"- Timezone: {summary.get('timezone')}",
        f"- Longitude: {summary.get('longitude')}",
        f"- Quality flags: {', '.join(f'{key}={value}' for key, value in sorted(flags.items()))}",
        f"- Chart generated: {has_chart}",
        "",
        "## Review Focus",
    ]
    lines.extend(f"- {item}" for item in focus_lines)
    lines.extend(
        [
            "",
            "## Source Claim Summary",
            "- Paste the external source claim, classical note, or reviewer expectation here.",
            "",
            "## Agreement Check",
            "- What matches between the source and the generated briefing?",
            "- What disagrees?",
            "- Which disagreement is due to chart mechanics versus interpretive choice?",
            "",
            "## Boundary Audit",
            "- Are late-Zi, solar-term, DST, and solar-time warnings sufficient?",
            "- Did any boundary condition materially change the chart?",
            "",
            "## Structure Review",
            "- Which structure candidate feels strongest and why?",
            "- Which candidates should be demoted or removed?",
            "",
            "## Useful-God Review",
            "- Are the useful-god candidates framed cautiously enough?",
            "- If you disagree, what ordering or family would you propose instead?",
            "",
            "## Final Verdict",
            "- Keep as-is",
            "- Adjust heuristics",
            "- Add a new regression case",
            "- Escalate for manual interpretation only",
            "",
        ]
    )
    return "\n".join(lines)


def build_review_verdict_template(
    *,
    case_id: str,
    label: str,
    source_reference: str | None,
    review_focus: list[str],
    normalized: dict,
    has_chart: bool,
) -> dict:
    summary = normalized["normalized"]
    return {
        "case_id": case_id,
        "label": label,
        "source_reference": source_reference,
        "workflow_state": normalized["workflow_state"],
        "has_chart": has_chart,
        "review_focus": review_focus,
        "birth_summary": {
            "birthplace": summary.get("birthplace"),
            "local_datetime": summary.get("local_datetime"),
            "timezone": summary.get("timezone"),
            "longitude": summary.get("longitude"),
        },
        "quality_flags": normalized["quality_flags"],
        "review_status": "pending",
        "reviewer": {
            "name": "",
            "reviewed_at": "",
        },
        "mechanics_review": {
            "calendar_handling": "undecided",
            "boundary_handling": "undecided",
            "solar_time_handling": "undecided",
            "uncertainty_language": "undecided",
            "notes": "",
        },
        "structure_review": {
            "best_candidate": "",
            "candidate_alignment": "undecided",
            "candidates_to_demote": [],
            "notes": "",
        },
        "useful_god_review": {
            "ordering_alignment": "undecided",
            "suggested_order": [],
            "notes": "",
        },
        "recommended_action": {
            "decision": "pending",
            "add_regression_case": False,
            "casebook_name": "",
            "notes": "",
        },
        "general_notes": "",
    }


def export_review_bundle(
    *,
    case_payload: dict,
    output_dir: Path,
    label: str | None = None,
    case_id: str | None = None,
    source_reference: str | None = None,
    review_focus: list[str] | None = None,
) -> Path:
    resolved_label = label or case_payload.get("label") or case_payload.get("source_note") or "BaZi review case"
    resolved_case_id = case_id or case_payload.get("case_id") or slugify(resolved_label)
    bundle_dir = output_dir / f"{resolved_case_id}-{slugify(resolved_label)}"
    bundle_dir.mkdir(parents=True, exist_ok=True)

    raw_input_path = bundle_dir / "input.json"
    normalized_path = bundle_dir / "normalized.json"
    chart_path = bundle_dir / "chart.json"
    analysis_path = bundle_dir / "analysis.json"
    report_path = bundle_dir / "report.md"
    review_notes_path = bundle_dir / "review-notes.md"
    review_verdict_path = bundle_dir / "review-verdict.json"

    write_json(raw_input_path, case_payload)
    run_step(NORMALIZE_SCRIPT, raw_input_path, normalized_path)
    normalized = load_json(normalized_path)

    if normalized["workflow_state"] != "needs-time-clarification":
        run_step(BUILD_SCRIPT, normalized_path, chart_path)
        run_step(EVALUATE_SCRIPT, chart_path, analysis_path)
        run_step(REPORT_SCRIPT, analysis_path, report_path)

    review_notes = build_review_notes(
        case_id=resolved_case_id,
        label=resolved_label,
        source_reference=source_reference,
        review_focus=review_focus or [],
        normalized=normalized,
        has_chart=normalized["workflow_state"] != "needs-time-clarification",
    )
    review_notes_path.write_text(review_notes, encoding="utf-8")
    if not review_verdict_path.exists():
        write_json(
            review_verdict_path,
            build_review_verdict_template(
                case_id=resolved_case_id,
                label=resolved_label,
                source_reference=source_reference,
                review_focus=review_focus or [],
                normalized=normalized,
                has_chart=normalized["workflow_state"] != "needs-time-clarification",
            ),
        )
    return bundle_dir


def main() -> int:
    args = parse_args()
    input_path = Path(args.input)
    payload = load_json(input_path)
    bundle_dir = export_review_bundle(
        case_payload=payload,
        output_dir=Path(args.output_dir),
        label=args.label,
        case_id=args.case_id,
        source_reference=args.source_reference,
        review_focus=args.review_focus,
    )
    print(bundle_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

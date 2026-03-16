#!/usr/bin/env python3
"""Convert autonomous sessions with feedback into learning records."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from register_learning_record import build_learning_record, load_json, write_json


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sessions-dir", required=True, help="Directory containing autonomous session folders.")
    parser.add_argument("--output-dir", required=True, help="Directory where learning records should be stored.")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing learning records.")
    return parser.parse_args()


def build_auto_review_verdict(meta: dict, feedback: dict) -> dict:
    outcomes = feedback.get("observed_outcomes", [])
    alignments = [item.get("alignment", "unclear") for item in outcomes]
    any_miss = "miss" in alignments
    any_partial = "partial" in alignments
    quality_flags = meta.get("quality_flags", {})

    if any_miss:
        review_status = "revise"
        decision = "adjust-heuristics"
    elif any_partial:
        review_status = "revise"
        decision = "adjust-heuristics"
    else:
        review_status = "approved"
        decision = "keep"

    add_regression_case = bool(
        feedback.get("promote_to_regression_candidate")
        or (any_miss and (quality_flags.get("requires_dual_chart") or quality_flags.get("requires_solar_time_review")))
    )
    return {
        "case_id": meta.get("session_id"),
        "label": meta.get("label"),
        "source_reference": feedback.get("source_reference"),
        "workflow_state": meta.get("workflow_state"),
        "has_chart": meta.get("files", {}).get("analysis") is not None,
        "review_focus": feedback.get("review_focus", []),
        "birth_summary": {},
        "quality_flags": quality_flags,
        "review_status": review_status,
        "reviewer": {"name": "automatic-feedback-ingest", "reviewed_at": meta.get("feedback_registered_at_utc", "")},
        "mechanics_review": {
            "calendar_handling": "undecided",
            "boundary_handling": "needs-review" if any_miss and (quality_flags.get("requires_dual_chart") or quality_flags.get("requires_solar_time_review")) else "undecided",
            "solar_time_handling": "needs-review" if quality_flags.get("requires_solar_time_review") and any_miss else "undecided",
            "uncertainty_language": "needs-review" if any_partial or any_miss else "undecided",
            "notes": feedback.get("review_summary", ""),
        },
        "structure_review": {"best_candidate": "", "candidate_alignment": "undecided", "candidates_to_demote": [], "notes": ""},
        "useful_god_review": {"ordering_alignment": "undecided", "suggested_order": [], "notes": ""},
        "recommended_action": {
            "decision": decision,
            "add_regression_case": add_regression_case,
            "casebook_name": feedback.get("casebook_name", ""),
            "notes": "Automatically generated from runtime feedback.",
        },
        "general_notes": feedback.get("review_summary", ""),
    }


def eligible_feedback(feedback: dict) -> bool:
    return feedback.get("consent") == "granted" and bool(feedback.get("observed_outcomes"))


def main() -> int:
    args = parse_args()
    sessions_dir = Path(args.sessions_dir)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    created = 0
    skipped = 0
    for session_dir in sorted(path for path in sessions_dir.iterdir() if path.is_dir()):
        meta_path = session_dir / "session-meta.json"
        feedback_path = session_dir / "feedback.json"
        if not meta_path.exists() or not feedback_path.exists():
            skipped += 1
            continue

        feedback = load_json(feedback_path)
        if not eligible_feedback(feedback):
            skipped += 1
            continue

        meta = load_json(meta_path)
        input_payload = load_json(session_dir / "input.json")
        normalized = load_json(session_dir / "normalized.json")
        analysis = load_json(session_dir / "analysis.json") if (session_dir / "analysis.json").exists() else None
        auto_review = build_auto_review_verdict(meta, feedback)
        record = build_learning_record(
            bundle_dir=session_dir,
            input_payload=input_payload,
            normalized=normalized,
            review_verdict=auto_review,
            analysis=analysis,
            observation=feedback,
        )
        output_path = output_dir / f"{record['case_id']}.json"
        if output_path.exists() and not args.overwrite:
            skipped += 1
            continue
        write_json(output_path, record)
        created += 1

    print(json.dumps({"created": created, "skipped": skipped}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

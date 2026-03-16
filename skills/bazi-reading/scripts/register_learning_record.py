#!/usr/bin/env python3
"""Register a reviewed BaZi case as a structured learning record."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle-dir", required=True, help="Path to a review bundle directory.")
    parser.add_argument("--observation", required=True, help="Path to a JSON file with follow-up observations.")
    parser.add_argument("--output-dir", required=True, help="Directory where learning records should be stored.")
    return parser.parse_args()


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def candidate_names(analysis: dict | None, key: str) -> list[str]:
    if not analysis:
        return []
    return [item.get("name") or item.get("element_label") or item.get("element") for item in analysis.get(key, [])]


def build_learning_record(
    *,
    bundle_dir: Path,
    input_payload: dict,
    normalized: dict,
    review_verdict: dict | None,
    analysis: dict | None,
    observation: dict,
) -> dict:
    case_id = observation.get("case_id") or (review_verdict or {}).get("case_id") or bundle_dir.name
    return {
        "case_id": case_id,
        "label": observation.get("label") or (review_verdict or {}).get("label") or bundle_dir.name,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "bundle_dir": str(bundle_dir),
        "source": {
            "type": observation.get("source_type", "user-feedback"),
            "reference": observation.get("source_reference"),
            "privacy_level": observation.get("privacy_level", "private"),
            "consent": observation.get("consent", "unknown"),
        },
        "birth_input": input_payload,
        "normalized_summary": {
            "workflow_state": normalized.get("workflow_state"),
            "quality_flags": normalized.get("quality_flags"),
            "birthplace": normalized["normalized"].get("birthplace"),
            "local_datetime": normalized["normalized"].get("local_datetime"),
            "timezone": normalized["normalized"].get("timezone"),
            "longitude": normalized["normalized"].get("longitude"),
        },
        "analysis_snapshot": {
            "primary_structure_candidates": candidate_names(analysis.get("primary_analysis") if analysis else None, "structure_candidates"),
            "primary_useful_god_candidates": candidate_names(analysis.get("primary_analysis") if analysis else None, "useful_god_candidates"),
            "boundary_warnings": (analysis.get("primary_analysis") or {}).get("boundary_warnings", []) if analysis else [],
            "variant_comparison": analysis.get("variant_comparison") if analysis else None,
            "solar_time_review_present": bool((analysis or {}).get("solar_time_review")),
        },
        "review_verdict_snapshot": review_verdict,
        "observation": observation,
        "learning_status": observation.get("learning_status", "collected"),
    }


def main() -> int:
    args = parse_args()
    bundle_dir = Path(args.bundle_dir)
    observation_path = Path(args.observation)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    input_payload = load_json(bundle_dir / "input.json")
    normalized = load_json(bundle_dir / "normalized.json")
    review_verdict = load_json(bundle_dir / "review-verdict.json") if (bundle_dir / "review-verdict.json").exists() else None
    analysis = load_json(bundle_dir / "analysis.json") if (bundle_dir / "analysis.json").exists() else None
    observation = load_json(observation_path)

    record = build_learning_record(
        bundle_dir=bundle_dir,
        input_payload=input_payload,
        normalized=normalized,
        review_verdict=review_verdict,
        analysis=analysis,
        observation=observation,
    )

    output_path = output_dir / f"{record['case_id']}.json"
    write_json(output_path, record)
    print(output_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

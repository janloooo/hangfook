#!/usr/bin/env python3
"""Run regression checks for representative BaZi workflow scenarios."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPTS_DIR.parent
NORMALIZE_SCRIPT = SCRIPTS_DIR / "normalize_birth_data.py"
BUILD_SCRIPT = SCRIPTS_DIR / "build_bazi_chart.py"
EVALUATE_SCRIPT = SCRIPTS_DIR / "evaluate_chart.py"
REPORT_SCRIPT = SCRIPTS_DIR / "render_report.py"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", action="append", help="Run only the named case. Repeat to select multiple.")
    return parser.parse_args()


def write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def run_step(script: Path, input_path: Path, output_path: Path) -> None:
    subprocess.run(
        [sys.executable, str(script), "--input", str(input_path), "--output", str(output_path)],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def run_full_pipeline(case_input: dict) -> dict:
    with tempfile.TemporaryDirectory(prefix="bazi-casebook-") as tmp_dir_name:
        tmp_dir = Path(tmp_dir_name)
        raw_input = tmp_dir / "input.json"
        normalized_path = tmp_dir / "normalized.json"
        chart_path = tmp_dir / "chart.json"
        analysis_path = tmp_dir / "analysis.json"
        report_path = tmp_dir / "report.md"

        write_json(raw_input, case_input)
        run_step(NORMALIZE_SCRIPT, raw_input, normalized_path)
        normalized = load_json(normalized_path)

        results = {"normalized": normalized}
        if normalized["workflow_state"] == "needs-time-clarification":
            return results

        run_step(BUILD_SCRIPT, normalized_path, chart_path)
        run_step(EVALUATE_SCRIPT, chart_path, analysis_path)
        run_step(REPORT_SCRIPT, analysis_path, report_path)
        results["chart"] = load_json(chart_path)
        results["analysis"] = load_json(analysis_path)
        results["report"] = report_path.read_text(encoding="utf-8")
        return results


def check_late_zi_dual_chart(results: dict) -> list[str]:
    errors: list[str] = []
    if not results["normalized"]["quality_flags"]["requires_dual_chart"]:
        errors.append("Expected requires_dual_chart to be true.")
    if not results.get("chart", {}).get("alternate_chart"):
        errors.append("Expected an alternate chart for the late-Zi case.")
    differences = results.get("analysis", {}).get("variant_comparison", {}).get("differences", [])
    if "day_master" not in differences:
        errors.append("Expected variant comparison to mention a day_master difference.")
    if "Alternate Chart" not in results.get("report", ""):
        errors.append("Expected the rendered report to include an Alternate Chart section.")
    return errors


def check_shanghai_dst_1990(results: dict) -> list[str]:
    errors: list[str] = []
    timezone_context = results["normalized"]["normalized"]["timezone_context"]
    if not timezone_context["dst_in_effect"]:
        errors.append("Expected DST to be active for the Shanghai 1990 summer case.")
    if results["normalized"]["normalized"]["local_datetime"].endswith("+09:00") is False:
        errors.append("Expected the normalized local datetime to keep the +09:00 offset.")
    if "DST in effect: True" not in results.get("report", ""):
        errors.append("Expected the rendered report to surface DST in effect.")
    return errors


def check_solar_term_boundary(results: dict) -> list[str]:
    errors: list[str] = []
    solar_terms = results.get("chart", {}).get("primary_chart", {}).get("solar_terms", {})
    boundary_flags = solar_terms.get("boundary_flags", {})
    if not boundary_flags.get("near_solar_term_24h"):
        errors.append("Expected the solar-term boundary case to be flagged within 24 hours.")
    if not boundary_flags.get("near_solar_term_6h"):
        errors.append("Expected the solar-term boundary case to be flagged within 6 hours.")
    boundary_warnings = results.get("analysis", {}).get("primary_analysis", {}).get("boundary_warnings", [])
    if not any("solar-term boundary" in warning for warning in boundary_warnings):
        errors.append("Expected an analysis boundary warning about the solar-term boundary.")
    return errors


def check_unknown_time_requires_clarification(results: dict) -> list[str]:
    errors: list[str] = []
    if results["normalized"]["workflow_state"] != "needs-time-clarification":
        errors.append("Expected unknown birth time to stop the workflow for clarification.")
    if "chart" in results:
        errors.append("Did not expect a chart to be built when birth time is unknown.")
    return errors


def check_true_solar_time_boundary(results: dict) -> list[str]:
    errors: list[str] = []
    solar_context = results["normalized"]["normalized"]["solar_time_context"]
    if not solar_context:
        errors.append("Expected a solar-time context when longitude is provided.")
        return errors
    if not solar_context["requires_solar_time_review"]:
        errors.append("Expected the solar-time case to require a solar-time review.")
    if solar_context["crosses_hour_pillar_boundary"] is False:
        errors.append("Expected the solar-time case to cross an hour-pillar boundary.")
    solar_review = results.get("chart", {}).get("solar_time_review")
    if not solar_review or not solar_review.get("chart"):
        errors.append("Expected a solar-time comparison chart to be built.")
    else:
        differing_pillars = solar_review["comparison_to_civil"]["differing_pillars"]
        if "time" not in differing_pillars:
            errors.append("Expected the solar-time comparison to change the time pillar.")
    if "## Solar Time Review" not in results.get("report", ""):
        errors.append("Expected the rendered report to include a Solar Time Review section.")
    return errors


CASES = [
    {
        "name": "late_zi_dual_chart",
        "description": "Late-Zi births should produce primary and alternate charts.",
        "input": {
            "birth_date": "1990-01-01",
            "birth_time": "23:30",
            "birthplace": "Shanghai, China",
            "timezone": "Asia/Shanghai",
            "gender": "male",
            "time_precision": "exact",
            "source_note": "casebook late-zi",
        },
        "check": check_late_zi_dual_chart,
    },
    {
        "name": "shanghai_dst_1990",
        "description": "Historical Shanghai DST should be preserved in the normalized payload and report.",
        "input": {
            "birth_date": "1990-06-15",
            "birth_time": "14:20",
            "birthplace": "Shanghai, China",
            "timezone": "Asia/Shanghai",
            "gender": "female",
            "time_precision": "exact",
            "source_note": "casebook dst",
        },
        "check": check_shanghai_dst_1990,
    },
    {
        "name": "solar_term_boundary",
        "description": "Births near a solar term should surface a visible boundary warning.",
        "input": {
            "birth_date": "1990-02-04",
            "birth_time": "10:10",
            "birthplace": "Shanghai, China",
            "timezone": "Asia/Shanghai",
            "gender": "male",
            "time_precision": "exact",
            "source_note": "casebook jieqi boundary",
        },
        "check": check_solar_term_boundary,
    },
    {
        "name": "unknown_time_requires_clarification",
        "description": "Missing birth time should block a definitive eight-character workflow.",
        "input": {
            "birth_date": "1990-02-04",
            "birthplace": "Shanghai, China",
            "timezone": "Asia/Shanghai",
            "time_precision": "unknown",
            "source_note": "casebook unknown time",
        },
        "check": check_unknown_time_requires_clarification,
    },
    {
        "name": "true_solar_time_boundary",
        "description": "Longitude-based apparent solar time should trigger a review when it crosses the hour pillar.",
        "input": {
            "birth_date": "1990-12-15",
            "birth_time": "13:20",
            "birthplace": "Kashgar, China",
            "longitude": 75.9898,
            "timezone": "Asia/Shanghai",
            "gender": "male",
            "time_precision": "exact",
            "source_note": "casebook true solar time",
        },
        "check": check_true_solar_time_boundary,
    },
]


def main() -> int:
    args = parse_args()
    selected = set(args.case or [])
    cases = [case for case in CASES if not selected or case["name"] in selected]
    if not cases:
        raise SystemExit("No matching case names were found.")

    failures = 0
    for case in cases:
        results = run_full_pipeline(case["input"])
        errors = case["check"](results)
        if errors:
            failures += 1
            print(f"[FAIL] {case['name']}: {case['description']}")
            for error in errors:
                print(f"  - {error}")
        else:
            print(f"[PASS] {case['name']}: {case['description']}")

    if failures:
        print(f"\n{failures} case(s) failed.")
        return 1

    print(f"\nAll {len(cases)} case(s) passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

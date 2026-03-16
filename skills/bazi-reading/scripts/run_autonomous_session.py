#!/usr/bin/env python3
"""Run a full BaZi workflow and persist an autonomous session bundle."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
NORMALIZE_SCRIPT = SCRIPTS_DIR / "normalize_birth_data.py"
BUILD_SCRIPT = SCRIPTS_DIR / "build_bazi_chart.py"
EVALUATE_SCRIPT = SCRIPTS_DIR / "evaluate_chart.py"
REPORT_SCRIPT = SCRIPTS_DIR / "render_report.py"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Path to the raw case input JSON.")
    parser.add_argument("--sessions-dir", required=True, help="Directory where autonomous sessions should be stored.")
    parser.add_argument("--session-id", help="Optional stable session id.")
    parser.add_argument("--label", help="Optional human-readable session label.")
    return parser.parse_args()


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "session"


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


def default_session_id(label: str | None) -> str:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    if not label:
        return f"session-{timestamp}"
    return f"{slugify(label)}-{timestamp}"


def main() -> int:
    args = parse_args()
    raw_input_path = Path(args.input)
    payload = load_json(raw_input_path)

    label = args.label or payload.get("label") or payload.get("source_note") or "Autonomous BaZi Session"
    session_id = args.session_id or payload.get("session_id") or default_session_id(label)
    sessions_dir = Path(args.sessions_dir)
    session_dir = sessions_dir / session_id
    session_dir.mkdir(parents=True, exist_ok=True)

    input_path = session_dir / "input.json"
    normalized_path = session_dir / "normalized.json"
    chart_path = session_dir / "chart.json"
    analysis_path = session_dir / "analysis.json"
    report_path = session_dir / "report.md"
    meta_path = session_dir / "session-meta.json"

    write_json(input_path, payload)
    run_step(NORMALIZE_SCRIPT, input_path, normalized_path)
    normalized = load_json(normalized_path)

    files = {
        "input": "input.json",
        "normalized": "normalized.json",
        "chart": None,
        "analysis": None,
        "report": None,
        "feedback": None,
    }
    if normalized["workflow_state"] != "needs-time-clarification":
        run_step(BUILD_SCRIPT, normalized_path, chart_path)
        run_step(EVALUATE_SCRIPT, chart_path, analysis_path)
        run_step(REPORT_SCRIPT, analysis_path, report_path)
        files["chart"] = "chart.json"
        files["analysis"] = "analysis.json"
        files["report"] = "report.md"

    meta = {
        "session_id": session_id,
        "label": label,
        "mode": "autonomous-runtime",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "workflow_state": normalized["workflow_state"],
        "recommendation": normalized["recommendation"],
        "quality_flags": normalized["quality_flags"],
        "ready_for_feedback": True,
        "feedback_status": "awaiting-feedback",
        "files": files,
    }
    write_json(meta_path, meta)
    print(session_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

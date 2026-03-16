#!/usr/bin/env python3
"""Run the autonomous BaZi improvement cycle and write consolidated reports."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
AUTO_REGISTER_SCRIPT = SCRIPTS_DIR / "auto_register_learning_records.py"
SUMMARIZE_LEARNING_SCRIPT = SCRIPTS_DIR / "summarize_learning_records.py"
GENERATE_PROPOSALS_SCRIPT = SCRIPTS_DIR / "generate_improvement_proposals.py"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sessions-dir", required=True, help="Directory containing autonomous runtime sessions.")
    parser.add_argument("--learning-dir", required=True, help="Directory where learning records should be stored.")
    parser.add_argument("--reports-dir", required=True, help="Directory where cycle reports should be written.")
    parser.add_argument("--overwrite-learning", action="store_true", help="Overwrite existing learning records.")
    return parser.parse_args()


def run_script(script: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(script), *args],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def main() -> int:
    args = parse_args()
    reports_dir = Path(args.reports_dir)
    reports_dir.mkdir(parents=True, exist_ok=True)

    register_args = ["--sessions-dir", args.sessions_dir, "--output-dir", args.learning_dir]
    if args.overwrite_learning:
        register_args.append("--overwrite")
    register_result = run_script(AUTO_REGISTER_SCRIPT, *register_args)
    register_summary = json.loads(register_result.stdout.strip() or "{}")

    learning_summary_path = reports_dir / "learning-summary.md"
    proposals_md_path = reports_dir / "improvement-proposals.md"
    proposals_json_path = reports_dir / "improvement-proposals.json"
    cycle_meta_path = reports_dir / "cycle-meta.json"

    run_script(SUMMARIZE_LEARNING_SCRIPT, "--root-dir", args.learning_dir, "--output", str(learning_summary_path))
    run_script(
        GENERATE_PROPOSALS_SCRIPT,
        "--root-dir",
        args.learning_dir,
        "--output",
        str(proposals_md_path),
        "--json-output",
        str(proposals_json_path),
    )

    proposals_payload = json.loads(proposals_json_path.read_text(encoding="utf-8"))
    cycle_meta = {
        "sessions_dir": args.sessions_dir,
        "learning_dir": args.learning_dir,
        "reports_dir": str(reports_dir),
        "register_summary": register_summary,
        "proposal_count": len(proposals_payload.get("proposals", [])),
        "report_files": {
            "learning_summary": learning_summary_path.name,
            "improvement_proposals_markdown": proposals_md_path.name,
            "improvement_proposals_json": proposals_json_path.name,
        },
    }
    cycle_meta_path.write_text(json.dumps(cycle_meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(cycle_meta, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

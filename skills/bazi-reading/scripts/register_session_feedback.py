#!/usr/bin/env python3
"""Attach structured user feedback to an autonomous BaZi session."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session-dir", required=True, help="Path to the autonomous session directory.")
    parser.add_argument("--feedback", required=True, help="Path to the feedback JSON file.")
    return parser.parse_args()


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    session_dir = Path(args.session_dir)
    feedback_payload = load_json(Path(args.feedback))
    feedback_path = session_dir / "feedback.json"
    meta_path = session_dir / "session-meta.json"

    write_json(feedback_path, feedback_payload)
    meta = load_json(meta_path)
    outcomes = feedback_payload.get("observed_outcomes", [])
    meta["feedback_status"] = "captured"
    meta["feedback_registered_at_utc"] = datetime.now(timezone.utc).isoformat()
    meta["feedback_summary"] = {
        "consent": feedback_payload.get("consent", "unknown"),
        "observed_outcome_count": len(outcomes),
        "source_type": feedback_payload.get("source_type", "user-feedback"),
    }
    meta["files"]["feedback"] = "feedback.json"
    write_json(meta_path, meta)
    print(feedback_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

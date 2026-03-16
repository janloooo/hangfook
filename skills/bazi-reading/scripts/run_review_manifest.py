#!/usr/bin/env python3
"""Build review bundles for every case in a manifest JSON file."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from export_review_bundle import export_review_bundle


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, help="Path to a review manifest JSON file.")
    parser.add_argument("--output-dir", required=True, help="Directory where all review bundles should be created.")
    parser.add_argument("--case", action="append", help="Optional case id filter. Repeat to select multiple.")
    return parser.parse_args()


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    args = parse_args()
    manifest = load_json(Path(args.manifest))
    cases = manifest.get("cases", [])
    selected = set(args.case or [])
    if selected:
        cases = [case for case in cases if case.get("id") in selected]
    if not cases:
        raise SystemExit("No cases matched the manifest selection.")

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    for case in cases:
        bundle_dir = export_review_bundle(
            case_payload=case["input"],
            output_dir=output_dir,
            label=case.get("label"),
            case_id=case.get("id"),
            source_reference=case.get("source_reference"),
            review_focus=case.get("review_focus", []),
        )
        print(bundle_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

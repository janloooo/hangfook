#!/usr/bin/env python3
"""Render a Markdown briefing from the structured BaZi analysis output."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Path to analysis JSON.")
    parser.add_argument("--output", help="Write the Markdown briefing to this path.")
    return parser.parse_args()


def load_json(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def dump_text(text: str, output_path: str | None) -> None:
    if output_path:
        Path(output_path).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)


def format_counter(counter_payload: dict) -> str:
    if not counter_payload:
        return "None"
    return ", ".join(f"{key}:{value}" for key, value in sorted(counter_payload.items()))


def format_structure_candidates(candidates: list[dict]) -> list[str]:
    if not candidates:
        return ["- None"]
    lines: list[str] = []
    for item in candidates:
        lines.append(f"- {item['name']} [{item['confidence']}]")
        lines.extend(f"  - {evidence}" for evidence in item["evidence"])
        if item.get("note"):
            lines.append(f"  - Note: {item['note']}")
    return lines


def format_useful_god_candidates(candidates: list[dict]) -> list[str]:
    if not candidates:
        return ["- None"]
    lines: list[str] = []
    for item in candidates:
        lines.append(
            f"- #{item['priority']} {item['element_label']} ({item['ten_god_family']}/{item['family_label']}) [{item['confidence']}]"
        )
        lines.append(f"  - Summary: {item['summary']}")
        lines.append(f"  - Reason: {item['reason']}")
    return lines


def format_variant_comparison(comparison: dict | None) -> list[str]:
    if not comparison:
        return ["- No alternate chart generated."]
    return [
        f"- Primary variant: {comparison['primary_variant']}",
        f"- Alternate variant: {comparison['alternate_variant']}",
        f"- Material differences: {', '.join(comparison['differences'])}",
    ]


def format_solar_time_context(context: dict | None) -> list[str]:
    if not context:
        return ["- Solar-time review: not available"]
    lines = [
        f"- Longitude: {context['longitude']}",
        f"- Apparent solar datetime: {context['apparent_solar_datetime']}",
        f"- Civil to apparent solar offset (minutes): {context['civil_to_apparent_offset_minutes']}",
        f"- Equation of time (minutes): {context['equation_of_time_minutes']}",
        f"- Civil shichen -> solar shichen: {context['civil_shichen']} -> {context['solar_shichen']}",
        f"- Solar-time review required: {context['requires_solar_time_review']}",
        f"- Solar-time source: {context['source']}",
    ]
    return lines


def build_section(analysis: dict, label: str) -> list[str]:
    lines = [f"### {label}"]
    day_master = analysis["day_master"]
    month_command = analysis["month_command"]
    lines.append(f"- Day master: {day_master['stem']} ({day_master['element_label']})")
    lines.append(
        f"- Month command: {month_command['branch']} / {month_command['season']} / {month_command['dominant_element_label']} / relation={month_command['season_relation_to_day_master']}"
    )
    hidden_sequence = ", ".join(
        f"{item['role']}:{item['stem']}/{item['ten_god']}" for item in month_command["hidden_stem_sequence"]
    )
    lines.append(f"- Month hidden sequence: {hidden_sequence}")
    lines.append(f"- Solar-term boundary distance: {month_command['solar_term_boundary_hours']} hours")
    lines.append(f"- Visible ten gods: {format_counter(analysis['counts']['visible_ten_gods'])}")
    lines.append(f"- Hidden ten gods: {format_counter(analysis['counts']['hidden_ten_gods'])}")
    lines.append(f"- Weighted elements: {format_counter(analysis['counts']['weighted_elements'])}")
    lines.append(f"- Direct roots: {', '.join(analysis['rooting']['direct_roots']) or 'None'}")
    lines.append(f"- Resource roots: {', '.join(analysis['rooting']['resource_roots']) or 'None'}")
    lines.append(f"- Support roots: {', '.join(analysis['rooting']['support_roots']) or 'None'} (score={analysis['rooting']['root_score']})")
    lines.append(f"- Stem relations: {', '.join(analysis['relations']['stems']) or 'None'}")
    branch_relations = analysis["relations"]["branches"]
    lines.append(f"- Branch clashes: {', '.join(branch_relations['clashes']) or 'None'}")
    lines.append(f"- Branch combinations: {', '.join(branch_relations['combinations']) or 'None'}")
    lines.append(f"- Branch harms: {', '.join(branch_relations['harms']) or 'None'}")
    precheck = analysis["strength_precheck"]
    lines.append(
        f"- Strength precheck: {precheck['signal']} (support={precheck['support_weight']}, drain={precheck['drain_weight']}, confidence={precheck['confidence']})"
    )
    lines.append(f"- Boundary warnings: {' | '.join(analysis['boundary_warnings']) or 'None'}")
    lines.append("- Structure candidates:")
    lines.extend(format_structure_candidates(analysis["structure_candidates"]))
    lines.append("- Useful-god candidates:")
    lines.extend(format_useful_god_candidates(analysis["useful_god_candidates"]))
    return lines


def build_report(payload: dict) -> str:
    normalized = payload["normalized_birth_data"]
    flags = normalized["quality_flags"]
    solar_time_context = normalized["normalized"].get("solar_time_context")
    lines = [
        "# BaZi Reading Briefing",
        "",
        "## Birth Data Summary",
        f"- Local datetime: {normalized['normalized']['local_datetime']}",
        f"- Longitude: {normalized['normalized'].get('longitude')}",
        f"- Timezone: {normalized['normalized']['timezone']}",
        f"- UTC offset at birth: {normalized['normalized']['timezone_context']['utc_offset']}",
        f"- DST in effect: {normalized['normalized']['timezone_context']['dst_in_effect']}",
        f"- Birthplace: {normalized['normalized'].get('birthplace') or 'Not provided'}",
        f"- Gender: {normalized['normalized'].get('gender') or 'Not provided'}",
        f"- Workflow state: {normalized['workflow_state']}",
        f"- Recommendation: {normalized['recommendation']}",
        f"- Quality flags: {format_counter(flags)}",
        "",
        "## Solar Time Context",
    ]
    lines.extend(format_solar_time_context(solar_time_context))
    lines.extend(
        [
            "",
        "## Chart Facts",
        ]
    )
    lines.extend(build_section(payload["primary_analysis"], "Primary Chart"))
    lines.append("")
    if payload.get("alternate_analysis"):
        lines.extend(build_section(payload["alternate_analysis"], "Alternate Chart"))
        lines.append("")
    solar_review = payload.get("solar_time_review")
    if solar_review and solar_review.get("analysis"):
        lines.append("## Solar Time Review")
        lines.extend(format_variant_comparison(solar_review.get("comparison_to_civil")))
        lines.extend(build_section(solar_review["analysis"], "Solar-Time Chart"))
        lines.append("")
        if solar_review.get("alternate_analysis"):
            lines.extend(build_section(solar_review["alternate_analysis"], "Solar-Time Alternate Chart"))
            lines.append("")
    lines.extend(
        [
            "## Interpretation Instructions",
            "- Start with month command and seasonal context.",
            "- Check whether rooting confirms or weakens the heuristic strength signal.",
            "- Review structure candidates before naming any格局.",
            "- Treat useful-god candidates as provisional until the structural pass feels stable.",
            "- If the solar-time review is present, compare civil and solar charts before settling the hour pillar and any hour-sensitive conclusions.",
            "- Discuss ten gods only after the structural pass.",
            "- Keep chart facts separate from interpretation.",
            "- Mention any late-Zi or solar-term boundary issue before final conclusions.",
            "",
            "## Variant Comparison",
        ]
    )
    lines.extend(format_variant_comparison(payload.get("variant_comparison")))
    lines.extend(
        [
            "",
            "## Uncertainty Notes",
            "- State what could change with a more precise birth time.",
            "- If alternate charts disagree, summarize both before choosing a main reading.",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> int:
    args = parse_args()
    payload = load_json(args.input)
    dump_text(build_report(payload), args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

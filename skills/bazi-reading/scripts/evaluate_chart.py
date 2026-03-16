#!/usr/bin/env python3
"""Extract deterministic evidence and Zi Ping-friendly heuristic signals from a BaZi chart."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

STEM_ELEMENTS = {
    "甲": "wood",
    "乙": "wood",
    "丙": "fire",
    "丁": "fire",
    "戊": "earth",
    "己": "earth",
    "庚": "metal",
    "辛": "metal",
    "壬": "water",
    "癸": "water",
}

ELEMENT_LABELS = {
    "wood": "木",
    "fire": "火",
    "earth": "土",
    "metal": "金",
    "water": "水",
}

SEASON_CONTEXT = {
    "寅": {"season": "spring", "dominant_element": "wood"},
    "卯": {"season": "spring", "dominant_element": "wood"},
    "辰": {"season": "spring-transition", "dominant_element": "earth"},
    "巳": {"season": "summer", "dominant_element": "fire"},
    "午": {"season": "summer", "dominant_element": "fire"},
    "未": {"season": "summer-transition", "dominant_element": "earth"},
    "申": {"season": "autumn", "dominant_element": "metal"},
    "酉": {"season": "autumn", "dominant_element": "metal"},
    "戌": {"season": "autumn-transition", "dominant_element": "earth"},
    "亥": {"season": "winter", "dominant_element": "water"},
    "子": {"season": "winter", "dominant_element": "water"},
    "丑": {"season": "winter-transition", "dominant_element": "earth"},
}

STEM_COMBINATIONS = {
    frozenset({"甲", "己"}): "甲己合",
    frozenset({"乙", "庚"}): "乙庚合",
    frozenset({"丙", "辛"}): "丙辛合",
    frozenset({"丁", "壬"}): "丁壬合",
    frozenset({"戊", "癸"}): "戊癸合",
}

BRANCH_CLASHES = {
    frozenset({"子", "午"}): "子午冲",
    frozenset({"丑", "未"}): "丑未冲",
    frozenset({"寅", "申"}): "寅申冲",
    frozenset({"卯", "酉"}): "卯酉冲",
    frozenset({"辰", "戌"}): "辰戌冲",
    frozenset({"巳", "亥"}): "巳亥冲",
}

BRANCH_COMBINATIONS = {
    frozenset({"子", "丑"}): "子丑合",
    frozenset({"寅", "亥"}): "寅亥合",
    frozenset({"卯", "戌"}): "卯戌合",
    frozenset({"辰", "酉"}): "辰酉合",
    frozenset({"巳", "申"}): "巳申合",
    frozenset({"午", "未"}): "午未合",
}

BRANCH_HARMS = {
    frozenset({"子", "未"}): "子未害",
    frozenset({"丑", "午"}): "丑午害",
    frozenset({"寅", "巳"}): "寅巳害",
    frozenset({"卯", "辰"}): "卯辰害",
    frozenset({"申", "亥"}): "申亥害",
    frozenset({"酉", "戌"}): "酉戌害",
}

GENERATES = {"wood": "fire", "fire": "earth", "earth": "metal", "metal": "water", "water": "wood"}
CONTROLS = {"wood": "earth", "fire": "metal", "earth": "water", "metal": "wood", "water": "fire"}

TEN_GOD_FAMILIES = {
    "比肩": "peer",
    "劫财": "peer",
    "正印": "resource",
    "偏印": "resource",
    "食神": "output",
    "伤官": "output",
    "正财": "wealth",
    "偏财": "wealth",
    "正官": "authority",
    "七杀": "authority",
}

FAMILY_LABELS = {
    "peer": "比劫",
    "resource": "印星",
    "output": "食伤",
    "wealth": "财星",
    "authority": "官杀",
}

STRUCTURE_LABELS = {
    "正官": "正官格",
    "七杀": "七杀格",
    "正财": "正财格",
    "偏财": "偏财格",
    "食神": "食神格",
    "伤官": "伤官格",
    "正印": "正印格",
    "偏印": "偏印格",
    "比肩": "建禄格",
    "劫财": "月劫格",
}

CONFIDENCE_ORDER = {"low": 0, "medium": 1, "high": 2}
MONTH_HIDDEN_ROLES = ("major", "secondary", "residual")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Path to chart JSON.")
    parser.add_argument("--output", help="Write the analysis JSON to this path.")
    return parser.parse_args()


def load_json(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def dump_json(payload: dict, output_path: str | None) -> None:
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    if output_path:
        Path(output_path).write_text(text + "\n", encoding="utf-8")
    else:
        sys.stdout.write(text + "\n")


def produced_by(element: str) -> str:
    for source, target in GENERATES.items():
        if target == element:
            return source
    raise ValueError(f"No producer for element {element}")


def controller_of(element: str) -> str:
    for source, target in CONTROLS.items():
        if target == element:
            return source
    raise ValueError(f"No controller for element {element}")


def relation_family_for_element(day_element: str, target_element: str) -> str:
    if target_element == day_element:
        return "peer"
    if target_element == produced_by(day_element):
        return "resource"
    if target_element == GENERATES[day_element]:
        return "output"
    if target_element == CONTROLS[day_element]:
        return "wealth"
    if target_element == controller_of(day_element):
        return "authority"
    raise ValueError(f"Unknown relation between {day_element} and {target_element}")


def pairwise_relations(values: list[str], mapping: dict[frozenset[str], str]) -> list[str]:
    results: list[str] = []
    for index, left in enumerate(values):
        for right in values[index + 1 :]:
            label = mapping.get(frozenset({left, right}))
            if label:
                results.append(label)
    return sorted(set(results))


def counter_to_dict(counter: Counter) -> dict:
    return {key: counter[key] for key in sorted(counter)}


def downgrade_confidence(base: str, *, approximate: bool = False, dual_chart: bool = False, near_solar_term: bool = False) -> str:
    score = CONFIDENCE_ORDER[base]
    if approximate:
        score -= 1
    if dual_chart:
        score -= 1
    if near_solar_term:
        score -= 1
    score = max(0, min(score, 2))
    return next(label for label, value in CONFIDENCE_ORDER.items() if value == score)


def build_boundary_warnings(quality_flags: dict, solar_terms: dict) -> list[str]:
    warnings: list[str] = []
    if quality_flags.get("approximate_time"):
        warnings.append("Birth time is approximate, so hour-pillar conclusions should stay provisional.")
    if quality_flags.get("requires_dual_chart"):
        warnings.append("Late-Zi birth: compare sect=2 and sect=1 day-boundary conventions before finalizing.")
    if quality_flags.get("requires_solar_time_review"):
        warnings.append("Civil clock time and apparent solar time cross a chart boundary, so compare both before finalizing.")
    boundary_flags = solar_terms.get("boundary_flags", {})
    if boundary_flags.get("near_solar_term_24h"):
        warnings.append("Birth time is close to a solar-term boundary, so month-command conclusions need extra caution.")
    return warnings


def build_visible_maps(pillars: dict) -> tuple[list[str], dict[str, str]]:
    visible_stems: list[str] = []
    visible_ten_gods_by_pillar: dict[str, str] = {}
    for pillar_name in ("year", "month", "time"):
        pillar = pillars[pillar_name]
        visible_stems.append(pillar["stem"])
        visible_ten_gods_by_pillar[pillar_name] = pillar["ten_god_stem"]
    return visible_stems, visible_ten_gods_by_pillar


def build_month_command_details(month_pillar: dict, visible_ten_gods_by_pillar: dict) -> list[dict]:
    details = []
    for index, (stem, ten_god) in enumerate(zip(month_pillar["hidden_stems"], month_pillar["ten_god_branch"])):
        role = MONTH_HIDDEN_ROLES[index] if index < len(MONTH_HIDDEN_ROLES) else f"layer-{index + 1}"
        details.append(
            {
                "stem": stem,
                "element": STEM_ELEMENTS[stem],
                "element_label": ELEMENT_LABELS[STEM_ELEMENTS[stem]],
                "ten_god": ten_god,
                "family": TEN_GOD_FAMILIES[ten_god],
                "role": role,
                "visible_in_pillars": [
                    pillar_name for pillar_name, pillar_ten_god in visible_ten_gods_by_pillar.items() if pillar_ten_god == ten_god
                ],
            }
        )
    return details


def build_rooting(pillars: dict, day_element: str, resource_element: str) -> dict:
    direct_roots: list[str] = []
    resource_roots: list[str] = []
    for pillar_name, pillar in pillars.items():
        hidden_elements = [STEM_ELEMENTS[item] for item in pillar["hidden_stems"]]
        if day_element in hidden_elements:
            direct_roots.append(pillar_name)
        if resource_element in hidden_elements:
            resource_roots.append(pillar_name)
    support_roots = sorted(set(direct_roots + resource_roots))
    root_score = len(direct_roots) * 2 + len([name for name in resource_roots if name not in direct_roots])
    return {
        "direct_roots": direct_roots,
        "resource_roots": resource_roots,
        "support_roots": support_roots,
        "root_score": root_score,
    }


def confidence_from_visibility(detail: dict, quality_flags: dict, near_solar_term: bool) -> str:
    if detail["role"] == "major" and detail["visible_in_pillars"]:
        base = "high"
    elif detail["role"] == "major":
        base = "medium"
    elif detail["visible_in_pillars"]:
        base = "medium"
    else:
        base = "low"
    return downgrade_confidence(
        base,
        approximate=quality_flags.get("approximate_time", False),
        dual_chart=quality_flags.get("requires_dual_chart", False),
        near_solar_term=near_solar_term,
    )


def build_structure_candidates(
    month_command_details: list[dict],
    visible_ten_gods: Counter,
    hidden_ten_gods: Counter,
    quality_flags: dict,
    near_solar_term: bool,
) -> list[dict]:
    candidates: list[dict] = []
    seen: set[tuple[str, str]] = set()
    present_ten_gods = set(visible_ten_gods) | set(hidden_ten_gods)

    def add_candidate(name: str, category: str, confidence: str, evidence: list[str], note: str | None = None) -> None:
        key = (name, category)
        if key in seen:
            return
        seen.add(key)
        payload = {"name": name, "category": category, "confidence": confidence, "evidence": evidence}
        if note:
            payload["note"] = note
        candidates.append(payload)

    primary_detail = month_command_details[0]
    primary_confidence = confidence_from_visibility(primary_detail, quality_flags, near_solar_term)
    if primary_detail["ten_god"] in {"比肩", "劫财"}:
        add_candidate(
            STRUCTURE_LABELS[primary_detail["ten_god"]] + "候选",
            "month-command",
            primary_confidence,
            [
                f"Month-command major qi is {primary_detail['ten_god']} from hidden stem {primary_detail['stem']}.",
                "比劫当令时，不宜直接把月令常格当成已成立，需要继续看透干和全局喜忌。",
            ],
            note="Treat this as a non-standard month-command pattern rather than a settled regular格.",
        )
    else:
        visibility_note = (
            f"It appears through stems in: {', '.join(primary_detail['visible_in_pillars'])}."
            if primary_detail["visible_in_pillars"]
            else "It is not visibly透干 in the non-day stems."
        )
        add_candidate(
            STRUCTURE_LABELS[primary_detail["ten_god"]] + "候选",
            "month-command",
            primary_confidence,
            [
                f"Month-command major qi is {primary_detail['ten_god']} from hidden stem {primary_detail['stem']}.",
                visibility_note,
            ],
            note="This is a candidate only. Final格局 still depends on whether the month-command claim survives the whole chart.",
        )

    for detail in month_command_details[1:]:
        if not detail["visible_in_pillars"]:
            continue
        add_candidate(
            STRUCTURE_LABELS[detail["ten_god"]] + "候选",
            "month-command-secondary",
            confidence_from_visibility(detail, quality_flags, near_solar_term),
            [
                f"Month branch carries {detail['ten_god']} through hidden stem {detail['stem']} ({detail['role']}).",
                f"It appears through stems in: {', '.join(detail['visible_in_pillars'])}.",
            ],
            note="Secondary藏干 candidates should not outrank the major qi without additional chart support.",
        )

    combined_patterns = [
        ("官印相生候选", {"正官"}, {"正印", "偏印"}, "authority-resource"),
        ("杀印相生候选", {"七杀"}, {"正印", "偏印"}, "authority-resource"),
        ("食神制杀候选", {"食神"}, {"七杀"}, "output-authority"),
        ("食神生财候选", {"食神"}, {"正财", "偏财"}, "output-wealth"),
        ("伤官佩印候选", {"伤官"}, {"正印", "偏印"}, "output-resource"),
        ("伤官生财候选", {"伤官"}, {"正财", "偏财"}, "output-wealth"),
    ]
    for name, left_group, right_group, category in combined_patterns:
        left_visible = sorted(left_group & set(visible_ten_gods))
        right_present = sorted(right_group & present_ten_gods)
        if not left_visible or not right_present:
            continue
        confidence = downgrade_confidence(
            "medium",
            approximate=quality_flags.get("approximate_time", False),
            dual_chart=quality_flags.get("requires_dual_chart", False),
            near_solar_term=near_solar_term,
        )
        add_candidate(
            name,
            category,
            confidence,
            [
                f"Visible stems show: {', '.join(left_visible)}.",
                f"The chart also contains: {', '.join(right_present)}.",
            ],
            note="Combined-pattern candidates only matter if the month-command and whole-chart support them.",
        )

    return candidates


def build_useful_god_candidates(
    day_element: str,
    season_relation: str,
    strength_signal: str,
    rooting: dict,
    quality_flags: dict,
    near_solar_term: bool,
) -> list[dict]:
    resource_element = produced_by(day_element)
    output_element = GENERATES[day_element]
    wealth_element = CONTROLS[day_element]
    authority_element = controller_of(day_element)

    if strength_signal == "support-heavy":
        order = [output_element, wealth_element, authority_element]
        summary = "The precheck leans support-heavy, so draining or regulating elements become the first balancing candidates."
    elif strength_signal == "drain-heavy":
        order = [resource_element, day_element, output_element]
        summary = "The precheck leans drain-heavy, so resource and peer support become the first balancing candidates."
    else:
        if season_relation in {"peer", "resource"}:
            order = [output_element, wealth_element, authority_element]
            summary = "The season already supports the day master, so balancing candidates lean toward outward-release elements."
        elif season_relation in {"wealth", "authority"}:
            order = [resource_element, day_element, output_element]
            summary = "The season presses the day master, so supportive elements move ahead in the candidate list."
        else:
            order = [output_element, resource_element, wealth_element]
            summary = "The chart looks mixed, so the candidate list stays conservative and balanced."

    seen: set[str] = set()
    candidates: list[dict] = []
    base_confidence = downgrade_confidence(
        "medium" if strength_signal != "mixed" else "low",
        approximate=quality_flags.get("approximate_time", False),
        dual_chart=quality_flags.get("requires_dual_chart", False),
        near_solar_term=near_solar_term,
    )
    for priority, element in enumerate(order, start=1):
        if element in seen:
            continue
        seen.add(element)
        family = relation_family_for_element(day_element, element)
        if family in {"resource", "peer"}:
            reason = "This candidate helps reinforce or restore the day master side of the chart."
        elif family == "output":
            reason = "This candidate helps vent excess support and keep the chart from closing up."
        elif family == "wealth":
            reason = "This candidate helps move support outward into财星 activity."
        else:
            reason = "This candidate helps regulate the day master through官杀 pressure."
        if rooting["root_score"] <= 1 and family in {"resource", "peer"}:
            reason += " Rooting is limited, so supportive elements deserve extra attention."
        candidates.append(
            {
                "priority": priority,
                "element": element,
                "element_label": ELEMENT_LABELS[element],
                "ten_god_family": family,
                "family_label": FAMILY_LABELS[family],
                "confidence": base_confidence,
                "method": "support-balance heuristic",
                "summary": summary,
                "reason": reason,
            }
        )
    return candidates


def evaluate_variant(variant_name: str, variant: dict, quality_flags: dict) -> dict:
    pillars = variant["pillars"]
    day_master = variant["day_master"]["stem"]
    day_element = STEM_ELEMENTS[day_master]
    resource_element = produced_by(day_element)
    output_element = GENERATES[day_element]
    wealth_element = CONTROLS[day_element]
    authority_element = controller_of(day_element)

    visible_stems, visible_ten_gods_by_pillar = build_visible_maps(pillars)
    hidden_stems = []
    visible_ten_gods = Counter()
    hidden_ten_gods = Counter()
    for pillar_name, pillar in pillars.items():
        if pillar_name != "day":
            visible_ten_gods.update([pillar["ten_god_stem"]])
        for ten_god in pillar["ten_god_branch"]:
            hidden_ten_gods.update([ten_god])
        for hidden in pillar["hidden_stems"]:
            hidden_stems.append(hidden)

    element_weights = Counter()
    for stem in visible_stems:
        element_weights[STEM_ELEMENTS[stem]] += 2
    for stem in hidden_stems:
        element_weights[STEM_ELEMENTS[stem]] += 1

    month_hidden = pillars["month"]["hidden_stems"]
    if month_hidden:
        element_weights[STEM_ELEMENTS[month_hidden[0]]] += 2

    support_weight = element_weights[day_element] + element_weights[resource_element]
    drain_weight = element_weights[output_element] + element_weights[wealth_element] + element_weights[authority_element]
    rooting = build_rooting(pillars, day_element, resource_element)

    month_branch = pillars["month"]["branch"]
    season_context = SEASON_CONTEXT[month_branch]
    season_relation = relation_family_for_element(day_element, season_context["dominant_element"])
    if support_weight >= drain_weight + 3:
        heuristic_signal = "support-heavy"
    elif drain_weight >= support_weight + 3:
        heuristic_signal = "drain-heavy"
    else:
        heuristic_signal = "mixed"

    solar_terms = variant["solar_terms"]
    near_solar_term = solar_terms.get("boundary_flags", {}).get("near_solar_term_24h", False)
    confidence = downgrade_confidence(
        "medium",
        approximate=quality_flags.get("approximate_time", False),
        dual_chart=quality_flags.get("requires_dual_chart", False),
        near_solar_term=near_solar_term,
    )

    branches = [pillars[name]["branch"] for name in ("year", "month", "day", "time")]
    stem_relations = pairwise_relations(visible_stems + [day_master], STEM_COMBINATIONS)
    branch_relations = {
        "clashes": pairwise_relations(branches, BRANCH_CLASHES),
        "combinations": pairwise_relations(branches, BRANCH_COMBINATIONS),
        "harms": pairwise_relations(branches, BRANCH_HARMS),
    }

    month_command_details = build_month_command_details(pillars["month"], visible_ten_gods_by_pillar)
    boundary_warnings = build_boundary_warnings(quality_flags, solar_terms)
    structure_candidates = build_structure_candidates(
        month_command_details,
        visible_ten_gods,
        hidden_ten_gods,
        quality_flags,
        near_solar_term,
    )
    useful_god_candidates = build_useful_god_candidates(
        day_element,
        season_relation,
        heuristic_signal,
        rooting,
        quality_flags,
        near_solar_term,
    )

    return {
        "variant": variant_name,
        "boundary_warnings": boundary_warnings,
        "day_master": {
            "stem": day_master,
            "element": day_element,
            "element_label": ELEMENT_LABELS[day_element],
            "resource_element": resource_element,
            "output_element": output_element,
            "wealth_element": wealth_element,
            "authority_element": authority_element,
        },
        "month_command": {
            "branch": month_branch,
            "season": season_context["season"],
            "dominant_element": season_context["dominant_element"],
            "dominant_element_label": ELEMENT_LABELS[season_context["dominant_element"]],
            "season_relation_to_day_master": season_relation,
            "hidden_stem_sequence": month_command_details,
            "solar_term_boundary_hours": solar_terms["closest_boundary_hours"],
        },
        "counts": {
            "visible_stems": counter_to_dict(Counter(visible_stems)),
            "hidden_stems": counter_to_dict(Counter(hidden_stems)),
            "visible_ten_gods": counter_to_dict(visible_ten_gods),
            "hidden_ten_gods": counter_to_dict(hidden_ten_gods),
            "weighted_elements": counter_to_dict(element_weights),
        },
        "rooting": {
            **rooting,
            "month_branch_hidden_stems": month_hidden,
        },
        "relations": {"stems": stem_relations, "branches": branch_relations},
        "strength_precheck": {
            "support_weight": support_weight,
            "drain_weight": drain_weight,
            "signal": heuristic_signal,
            "confidence": confidence,
            "warning": "Use this only as a precheck. Final strength and useful-god claims still require Zi Ping reasoning.",
        },
        "structure_candidates": structure_candidates,
        "useful_god_candidates": useful_god_candidates,
        "analysis_checklist": [
            "Confirm whether the month-command major qi actually governs the chart or is overridden by stronger whole-chart evidence.",
            "Check whether rooting and visible stems confirm the current support/drain signal.",
            "Review the structure candidates before naming a格局 in prose.",
            "Treat useful-god candidates as provisional unless the structure reading is already stable.",
            "State all boundary warnings before any strong conclusion.",
        ],
    }


def compare_variants(primary: dict, alternate: dict | None) -> dict | None:
    if not alternate:
        return None
    differences = []
    for field in ("day_master", "month_command"):
        if primary[field] != alternate[field]:
            differences.append(field)
    if primary["relations"] != alternate["relations"]:
        differences.append("relations")
    if primary["strength_precheck"]["signal"] != alternate["strength_precheck"]["signal"]:
        differences.append("strength_precheck")
    if [item["name"] for item in primary["structure_candidates"]] != [item["name"] for item in alternate["structure_candidates"]]:
        differences.append("structure_candidates")
    if [item["element"] for item in primary["useful_god_candidates"]] != [item["element"] for item in alternate["useful_god_candidates"]]:
        differences.append("useful_god_candidates")
    return {
        "differences": differences or ["pillars-only"],
        "primary_variant": primary["variant"],
        "alternate_variant": alternate["variant"],
    }


def build_solar_time_review(payload: dict, quality_flags: dict, primary: dict) -> dict | None:
    review = payload.get("solar_time_review")
    if not review:
        return None
    result = {"context": review["context"], "analysis": None, "alternate_analysis": None, "comparison_to_civil": None}
    if review.get("chart"):
        result["analysis"] = evaluate_variant("solar-primary", review["chart"], quality_flags)
        result["comparison_to_civil"] = compare_variants(primary, result["analysis"])
    if review.get("alternate_chart"):
        result["alternate_analysis"] = evaluate_variant("solar-alternate", review["alternate_chart"], quality_flags)
    result["chart_comparison"] = review.get("comparison_to_civil")
    return result


def main() -> int:
    args = parse_args()
    payload = load_json(args.input)
    quality_flags = payload["normalized_birth_data"]["quality_flags"]
    primary = evaluate_variant("primary", payload["primary_chart"], quality_flags)
    alternate = evaluate_variant("alternate", payload["alternate_chart"], quality_flags) if payload.get("alternate_chart") else None

    output = {
        "normalized_birth_data": payload["normalized_birth_data"],
        "primary_analysis": primary,
        "alternate_analysis": alternate,
        "variant_comparison": compare_variants(primary, alternate),
        "solar_time_review": build_solar_time_review(payload, quality_flags, primary),
    }
    dump_json(output, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

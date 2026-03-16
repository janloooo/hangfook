#!/usr/bin/env python3
"""Build a BaZi chart from normalized birth data."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

try:
    from lunar_python import Solar
except ImportError as exc:  # pragma: no cover - exercised via CLI
    raise SystemExit("lunar_python is required. Install it with: pip install lunar_python") from exc

PILLAR_NAMES = ("year", "month", "day", "time")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Path to normalized birth-data JSON.")
    parser.add_argument("--output", help="Write the chart JSON to this path.")
    parser.add_argument("--primary-sect", type=int, default=2, choices=(1, 2), help="Day-boundary convention.")
    parser.add_argument("--yun-sect", type=int, default=1, choices=(1, 2), help="Luck-cycle calculation convention.")
    return parser.parse_args()


def load_json(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def dump_json(payload: dict, output_path: str | None) -> None:
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    if output_path:
        Path(output_path).write_text(text + "\n", encoding="utf-8")
    else:
        sys.stdout.write(text + "\n")


def parse_local_datetime(value: str | None) -> datetime:
    if not value:
        raise SystemExit("A local birth datetime is required to build a full BaZi chart.")
    return datetime.fromisoformat(value)


def is_late_zi(local_dt: datetime) -> bool:
    return local_dt.hour == 23


def gender_to_yun_value(gender: str | None) -> int | None:
    if gender is None:
        return None
    normalized = gender.strip().lower()
    if normalized in {"male", "man", "m", "男"}:
        return 1
    if normalized in {"female", "woman", "f", "女"}:
        return 0
    return None


def pillar_payload(eight_char, prefix: str) -> dict:
    prefix_title = prefix.capitalize()
    return {
        "pillar": getattr(eight_char, f"get{prefix_title}")(),
        "stem": getattr(eight_char, f"get{prefix_title}Gan")(),
        "branch": getattr(eight_char, f"get{prefix_title}Zhi")(),
        "hidden_stems": getattr(eight_char, f"get{prefix_title}HideGan")(),
        "ten_god_stem": getattr(eight_char, f"get{prefix_title}ShiShenGan")(),
        "ten_god_branch": getattr(eight_char, f"get{prefix_title}ShiShenZhi")(),
        "five_elements": getattr(eight_char, f"get{prefix_title}WuXing")(),
        "na_yin": getattr(eight_char, f"get{prefix_title}NaYin")(),
        "di_shi": getattr(eight_char, f"get{prefix_title}DiShi")(),
        "xun": getattr(eight_char, f"get{prefix_title}Xun")(),
        "xun_kong": getattr(eight_char, f"get{prefix_title}XunKong")(),
    }


def solar_term_payload(jie_qi) -> dict:
    solar = jie_qi.getSolar()
    return {"name": jie_qi.getName(), "datetime": solar.toYmdHms()}


def build_solar_term_context(local_dt: datetime, prev_jie_qi, next_jie_qi) -> dict:
    prev_jie_dt = datetime.strptime(prev_jie_qi.getSolar().toYmdHms(), "%Y-%m-%d %H:%M:%S")
    next_jie_dt = datetime.strptime(next_jie_qi.getSolar().toYmdHms(), "%Y-%m-%d %H:%M:%S")
    hours_from_prev = round((local_dt.replace(tzinfo=None) - prev_jie_dt) / timedelta(hours=1), 2)
    hours_to_next = round((next_jie_dt - local_dt.replace(tzinfo=None)) / timedelta(hours=1), 2)
    closest_hours = round(min(abs(hours_from_prev), abs(hours_to_next)), 2)
    return {
        "prev": solar_term_payload(prev_jie_qi),
        "next": solar_term_payload(next_jie_qi),
        "hours_from_prev": hours_from_prev,
        "hours_to_next": hours_to_next,
        "closest_boundary_hours": closest_hours,
        "boundary_flags": {
            "near_solar_term_24h": closest_hours <= 24,
            "near_solar_term_6h": closest_hours <= 6,
        },
    }


def build_yun_payload(eight_char, gender_value: int | None, yun_sect: int) -> dict | None:
    if gender_value is None:
        return None
    yun = eight_char.getYun(gender_value, sect=yun_sect)
    da_yun = []
    for item in yun.getDaYun()[:8]:
        da_yun.append(
            {
                "index": item.getIndex(),
                "gan_zhi": item.getGanZhi(),
                "start_year": item.getStartYear(),
                "end_year": item.getEndYear(),
                "start_age": item.getStartAge(),
                "end_age": item.getEndAge(),
            }
        )
    return {
        "start_solar": yun.getStartSolar().toYmdHms(),
        "start_offset": {
            "years": yun.getStartYear(),
            "months": yun.getStartMonth(),
            "days": yun.getStartDay(),
            "hours": yun.getStartHour(),
        },
        "da_yun": da_yun,
    }


def build_chart_variant(local_dt: datetime, sect: int, gender_value: int | None, yun_sect: int) -> dict:
    solar = Solar.fromYmdHms(local_dt.year, local_dt.month, local_dt.day, local_dt.hour, local_dt.minute, local_dt.second)
    lunar = solar.getLunar()
    eight_char = lunar.getEightChar()
    eight_char.setSect(sect)

    prev_jie_qi = lunar.getPrevJieQi()
    next_jie_qi = lunar.getNextJieQi()

    pillars = {name: pillar_payload(eight_char, name) for name in PILLAR_NAMES}
    return {
        "sect": sect,
        "solar_datetime": solar.toYmdHms(),
        "lunar_date": lunar.toFullString(),
        "pillars": pillars,
        "day_master": {
            "stem": eight_char.getDayGan(),
            "branch": eight_char.getDayZhi(),
            "pillar": eight_char.getDay(),
        },
        "auxiliary": {
            "tai_yuan": eight_char.getTaiYuan(),
            "ming_gong": eight_char.getMingGong(),
            "shen_gong": eight_char.getShenGong(),
            "tai_xi": eight_char.getTaiXi(),
        },
        "solar_terms": build_solar_term_context(local_dt, prev_jie_qi, next_jie_qi),
        "yun": build_yun_payload(eight_char, gender_value, yun_sect),
    }


def compare_chart_variants(left: dict, right: dict, left_label: str, right_label: str) -> dict:
    differing_pillars = [
        pillar_name
        for pillar_name in PILLAR_NAMES
        if left["pillars"][pillar_name]["pillar"] != right["pillars"][pillar_name]["pillar"]
    ]
    return {
        "left_label": left_label,
        "right_label": right_label,
        "differing_pillars": differing_pillars,
        "day_master_changed": left["day_master"]["pillar"] != right["day_master"]["pillar"],
    }


def main() -> int:
    args = parse_args()
    payload = load_json(args.input)
    local_dt = parse_local_datetime(payload["normalized"]["local_datetime"])
    quality_flags = payload.get("quality_flags", {})
    gender_value = gender_to_yun_value(payload["normalized"].get("gender"))
    solar_time_context = payload["normalized"].get("solar_time_context")

    primary = build_chart_variant(local_dt, args.primary_sect, gender_value, args.yun_sect)
    alternate = None
    if quality_flags.get("requires_dual_chart"):
        alternate_sect = 1 if args.primary_sect == 2 else 2
        alternate = build_chart_variant(local_dt, alternate_sect, gender_value, args.yun_sect)

    solar_time_review = None
    if solar_time_context:
        solar_time_review = {
            "context": solar_time_context,
            "chart": None,
            "alternate_chart": None,
            "comparison_to_civil": None,
        }
        if solar_time_context.get("requires_solar_time_review"):
            solar_dt = parse_local_datetime(solar_time_context["apparent_solar_datetime"])
            solar_chart = build_chart_variant(solar_dt, args.primary_sect, gender_value, args.yun_sect)
            solar_time_review["chart"] = solar_chart
            if is_late_zi(solar_dt):
                alternate_sect = 1 if args.primary_sect == 2 else 2
                solar_time_review["alternate_chart"] = build_chart_variant(solar_dt, alternate_sect, gender_value, args.yun_sect)
            solar_time_review["comparison_to_civil"] = compare_chart_variants(
                primary,
                solar_chart,
                "civil-primary",
                "solar-primary",
            )

    output = {
        "normalized_birth_data": payload,
        "primary_chart": primary,
        "alternate_chart": alternate,
        "solar_time_review": solar_time_review,
    }
    dump_json(output, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

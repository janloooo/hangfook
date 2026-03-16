#!/usr/bin/env python3
"""Normalize BaZi reading input into a canonical JSON payload."""

from __future__ import annotations

import argparse
import json
import sys
from calendar import isleap
from datetime import datetime, timedelta
from math import cos, pi, sin
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

SHICHEN_BOUNDARIES = [23 * 60] + [hour * 60 for hour in range(1, 24, 2)]
SHICHEN_LABELS = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Path to the raw birth-data JSON.")
    parser.add_argument("--output", help="Write the normalized JSON to this path.")
    return parser.parse_args()


def load_json(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def dump_json(payload: dict, output_path: str | None) -> None:
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    if output_path:
        Path(output_path).write_text(text + "\n", encoding="utf-8")
    else:
        sys.stdout.write(text + "\n")


def parse_local_datetime(payload: dict, timezone_name: str) -> tuple[datetime | None, list[str]]:
    notes: list[str] = []
    if payload.get("birth_datetime_local"):
        raw_value = payload["birth_datetime_local"].strip()
        for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
            try:
                parsed = datetime.strptime(raw_value, fmt)
                return parsed.replace(tzinfo=ZoneInfo(timezone_name)), notes
            except ValueError:
                continue
        raise ValueError("birth_datetime_local must be ISO-like, for example 1990-01-01T23:30.")

    birth_date = payload.get("birth_date")
    birth_time = payload.get("birth_time")
    if not birth_date or not birth_time:
        return None, notes

    time_formats = ("%H:%M:%S", "%H:%M")
    parsed_time = None
    for fmt in time_formats:
        try:
            parsed_time = datetime.strptime(f"{birth_date} {birth_time}", f"%Y-%m-%d {fmt}")
            break
        except ValueError:
            continue
    if parsed_time is None:
        raise ValueError("birth_time must use HH:MM or HH:MM:SS.")
    return parsed_time.replace(tzinfo=ZoneInfo(timezone_name)), notes


def minutes_to_nearest_shichen_boundary(local_dt: datetime) -> int:
    current_minutes = local_dt.hour * 60 + local_dt.minute
    candidates = SHICHEN_BOUNDARIES + [value - 24 * 60 for value in SHICHEN_BOUNDARIES] + [
        value + 24 * 60 for value in SHICHEN_BOUNDARIES
    ]
    return min(abs(current_minutes - boundary) for boundary in candidates)


def shichen_label(local_dt: datetime) -> str:
    if local_dt.hour in {23, 0}:
        return SHICHEN_LABELS[0]
    return SHICHEN_LABELS[(local_dt.hour + 1) // 2]


def parse_longitude(payload: dict) -> float | None:
    raw_longitude = payload.get("longitude")
    if raw_longitude in (None, ""):
        return None
    try:
        longitude = float(raw_longitude)
    except (TypeError, ValueError) as exc:
        raise SystemExit("longitude must be a decimal degree value, east positive and west negative.") from exc
    if not -180 <= longitude <= 180:
        raise SystemExit("longitude must be between -180 and 180 degrees.")
    return longitude


def equation_of_time_minutes(local_dt: datetime) -> float:
    day_of_year = local_dt.timetuple().tm_yday
    days_in_year = 366 if isleap(local_dt.year) else 365
    decimal_hours = local_dt.hour + local_dt.minute / 60 + local_dt.second / 3600
    gamma = 2 * pi / days_in_year * (day_of_year - 1 + (decimal_hours - 12) / 24)
    return 229.18 * (
        0.000075
        + 0.001868 * cos(gamma)
        - 0.032077 * sin(gamma)
        - 0.014615 * cos(2 * gamma)
        - 0.040849 * sin(2 * gamma)
    )


def build_solar_time_context(local_dt: datetime | None, longitude: float | None, timezone_context: dict) -> dict | None:
    if local_dt is None or longitude is None:
        return None
    utc_offset_hours = local_dt.utcoffset().total_seconds() / 3600 if local_dt.utcoffset() else 0.0
    eqtime = equation_of_time_minutes(local_dt)
    civil_to_apparent_offset = eqtime + 4 * longitude - 60 * utc_offset_hours
    apparent_solar_dt = local_dt + timedelta(minutes=civil_to_apparent_offset)
    civil_shichen = shichen_label(local_dt)
    solar_shichen = shichen_label(apparent_solar_dt)
    civil_late_zi = local_dt.hour == 23
    solar_late_zi = apparent_solar_dt.hour == 23
    return {
        "enabled": True,
        "longitude": longitude,
        "equation_of_time_minutes": round(eqtime, 2),
        "utc_offset_hours": round(utc_offset_hours, 2),
        "civil_to_apparent_offset_minutes": round(civil_to_apparent_offset, 2),
        "apparent_solar_datetime": apparent_solar_dt.isoformat(),
        "civil_shichen": civil_shichen,
        "solar_shichen": solar_shichen,
        "crosses_hour_pillar_boundary": civil_shichen != solar_shichen,
        "crosses_late_zi_boundary": civil_late_zi != solar_late_zi,
        "crosses_calendar_day": local_dt.date() != apparent_solar_dt.date(),
        "requires_solar_time_review": civil_shichen != solar_shichen or civil_late_zi != solar_late_zi,
        "solar_late_zi": solar_late_zi,
        "source": "NOAA-style equation-of-time approximation",
        "timezone_context": timezone_context,
    }


def build_quality_flags(payload: dict, local_dt: datetime | None, solar_time_context: dict | None) -> dict:
    precision = payload.get("time_precision", "exact")
    approximate_time = precision != "exact"
    unknown_time = local_dt is None
    late_zi = bool(local_dt and local_dt.hour == 23)
    near_midnight = bool(local_dt and (local_dt.hour == 23 or (local_dt.hour == 0 and local_dt.minute < 60)))
    near_shichen_boundary = bool(local_dt and minutes_to_nearest_shichen_boundary(local_dt) <= 15)
    requires_dual_chart = late_zi
    return {
        "time_precision": precision,
        "approximate_time": approximate_time,
        "unknown_time": unknown_time,
        "late_zi": late_zi,
        "near_midnight": near_midnight,
        "near_shichen_boundary": near_shichen_boundary,
        "requires_dual_chart": requires_dual_chart,
        "solar_time_available": bool(solar_time_context),
        "solar_time_crosses_hour_boundary": bool(solar_time_context and solar_time_context["crosses_hour_pillar_boundary"]),
        "solar_time_crosses_late_zi_boundary": bool(solar_time_context and solar_time_context["crosses_late_zi_boundary"]),
        "requires_solar_time_review": bool(solar_time_context and solar_time_context["requires_solar_time_review"]),
    }


def build_timezone_context(local_dt: datetime | None) -> dict:
    if local_dt is None:
        return {"utc_offset": None, "dst_in_effect": None}
    offset = local_dt.utcoffset()
    dst = local_dt.dst()
    return {
        "utc_offset": str(offset) if offset is not None else None,
        "dst_in_effect": bool(dst and dst.total_seconds() != 0),
    }


def main() -> int:
    args = parse_args()
    payload = load_json(args.input)
    timezone_name = payload.get("timezone")
    if not timezone_name:
        raise SystemExit("timezone is required. Use an IANA timezone such as Asia/Shanghai.")
    try:
        ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError as exc:
        raise SystemExit(f"Unknown timezone: {timezone_name}") from exc

    try:
        local_dt, notes = parse_local_datetime(payload, timezone_name)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc

    longitude = parse_longitude(payload)
    timezone_context = build_timezone_context(local_dt)
    solar_time_context = build_solar_time_context(local_dt, longitude, timezone_context)
    quality_flags = build_quality_flags(payload, local_dt, solar_time_context)
    if timezone_context["dst_in_effect"]:
        notes.append("Historical daylight saving time is active for the supplied local datetime.")
    if solar_time_context and solar_time_context["requires_solar_time_review"]:
        notes.append("Civil clock time and apparent solar time cross a chart boundary; compare both before finalizing.")

    if quality_flags["unknown_time"]:
        workflow_state = "needs-time-clarification"
        recommendation = "Do not produce a definitive eight-character reading until a birth time is supplied."
    elif (
        quality_flags["approximate_time"]
        or quality_flags["requires_dual_chart"]
        or quality_flags["requires_solar_time_review"]
    ):
        workflow_state = "provisional"
        recommendation = "Continue, but keep boundary warnings visible and compare alternate charts or solar-time charts when required."
    else:
        workflow_state = "ready"
        recommendation = "Birth data quality is sufficient for a first-pass chart."

    normalized = {
        "raw_input": payload,
        "normalized": {
            "birthplace": payload.get("birthplace"),
            "longitude": longitude,
            "timezone": timezone_name,
            "timezone_context": timezone_context,
            "gender": payload.get("gender"),
            "source_note": payload.get("source_note"),
            "local_datetime": local_dt.isoformat() if local_dt else None,
            "utc_datetime": local_dt.astimezone(ZoneInfo("UTC")).isoformat() if local_dt else None,
            "solar_time_context": solar_time_context,
        },
        "quality_flags": quality_flags,
        "notes": notes,
        "workflow_state": workflow_state,
        "recommendation": recommendation,
    }
    dump_json(normalized, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

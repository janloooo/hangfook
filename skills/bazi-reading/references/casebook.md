# Validation Casebook

Use this file when updating the rule engine or calendar handling.

## Purpose

These cases do not prove metaphysical truth. They exist to catch mechanical regressions and to verify that the skill keeps its uncertainty language intact when the input is fragile.

## Coverage

- `late_zi_dual_chart`: verifies that late-Zi births trigger a dual-chart workflow and keep alternate-chart language visible.
- `shanghai_dst_1990`: verifies that historical timezone and DST handling are preserved.
- `solar_term_boundary`: verifies that near-jieqi births surface a month-command boundary warning.
- `true_solar_time_boundary`: verifies that longitude-based apparent solar time can trigger an additional comparison chart.
- `unknown_time_requires_clarification`: verifies that missing birth times stop the workflow before a full chart is claimed.

## How to use

Run:

```bash
python3 {baseDir}/scripts/run_casebook.py
```

Run this after:

- changing any calendar logic
- changing late-Zi behavior
- changing structure-candidate heuristics
- changing the user-facing report format

If a case fails, inspect the generated stage outputs before changing the expected result. Prefer tightening the logic over weakening the casebook.

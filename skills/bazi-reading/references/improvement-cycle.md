# Improvement Cycle

Use this file when you want the skill to update its learning backlog automatically without blocking live readings.

## One-cycle command

Run:

```bash
python3 {baseDir}/scripts/run_autonomous_improvement_cycle.py --sessions-dir /tmp/bazi-sessions --learning-dir /tmp/bazi-learning-records --reports-dir /tmp/bazi-improvement-reports
```

This performs three steps:

1. convert eligible sessions into learning records
2. summarize the learning corpus
3. generate machine-readable improvement proposals

## Outputs

The cycle writes:

- `learning-summary.md`
- `improvement-proposals.md`
- `improvement-proposals.json`
- `cycle-meta.json`

## Rule

The cycle may update the backlog automatically, but it must not auto-edit the skill logic. Use the generated proposal list to decide which heuristic changes or regression cases to implement next.

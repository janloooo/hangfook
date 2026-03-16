---
name: bazi-reading
description: Structured BaZi (Four Pillars) chart analysis with a rule-engine-first workflow for birth-data normalization, pillar generation, evidence extraction, and cautious fortune-reading summaries. Use when Codex needs to help with BaZi or Si Zhu work such as collecting birth details, converting local birth time into a chart, checking solar-term or late-Zi edge cases, interpreting day master/month command/ten gods/luck cycles, or drafting a clearly sourced reading with uncertainty notes.
---

# Bazi Reading

## Overview

Use a two-layer workflow. Let scripts normalize the birth data, compute the chart, and extract structured evidence first; let the model explain only after the evidence pack is complete.

Default to a Zi Ping style reading order: `calendar quality -> day master -> month command -> rooting and透干 -> structure -> ten gods -> luck cycles -> narrative summary`. Do not mix unrelated schools or jump straight to personality claims.

## Workflow

### 0. Prefer the autonomous runtime for production use

For an end-user reading that should stay fully automatic, run:

```bash
python3 {baseDir}/scripts/run_autonomous_session.py --input /tmp/case.json --sessions-dir /tmp/bazi-sessions
```

Read [references/autonomous-runtime.md](./references/autonomous-runtime.md) before using the runtime session flow. Use the manual stage-by-stage commands below when debugging, validating, or building review bundles.

### 1. Collect exact birth inputs

Require these fields before any definitive reading:

- Gregorian birth date
- Local birth time if known
- Birthplace
- IANA timezone if known
- Longitude in decimal degrees when the user wants maximum timing accuracy or the birthplace is far from the timezone meridian
- Gender only when the user wants luck-cycle timing and start age
- Time precision: `exact`, `approximate`, or `unknown`
- Any source note such as birth certificate, family memory, or estimated time

If the birth time is unknown, say that a full eight-character reading is not reliable and offer either a limited three-pillar discussion or a request for better data. Never invent a time.

### 2. Normalize the birth data

Run:

```bash
python3 {baseDir}/scripts/normalize_birth_data.py --input /tmp/bazi-input.json --output /tmp/bazi-normalized.json
```

Use the normalized payload as the single source of truth for downstream steps. Read [references/calendar-boundaries.md](./references/calendar-boundaries.md) whenever any quality flag appears.
Read [references/true-solar-time.md](./references/true-solar-time.md) whenever longitude is provided.

Stop and clarify with the user when:

- timezone is missing or obviously wrong
- time precision is `unknown`
- the script flags `requires_dual_chart`
- the script flags `requires_solar_time_review`
- the birth time is near a solar-term boundary and the reported time is approximate
- there is a DST ambiguity that can change the hour pillar

### 3. Build the chart

Run:

```bash
python3 {baseDir}/scripts/build_bazi_chart.py --input /tmp/bazi-normalized.json --output /tmp/bazi-chart.json
```

This script expects `lunar_python` to be available. It produces the primary chart with `sect=2` and, for late-Zi births, an alternate `sect=1` chart so you can compare the day pillar before finalizing.

### 4. Extract rule-engine evidence

Run:

```bash
python3 {baseDir}/scripts/evaluate_chart.py --input /tmp/bazi-chart.json --output /tmp/bazi-analysis.json
```

Before interpreting, read [references/ziping-core.md](./references/ziping-core.md). Treat the script output as a fact pack:

- day master and month command
- visible stems, branches, and hidden stems
- ten-god distribution
- root and support signals
- branch and stem relations
- month-command hidden-stem sequence
- structure candidates
- useful-god candidates
- civil-time versus solar-time comparison when available
- heuristic strength precheck
- uncertainty flags
- primary vs alternate chart differences when present

Do not treat the heuristic strength precheck, structure candidates, or useful-god candidates as the final verdict. They are structured starting points that still need Zi Ping reasoning.

### 5. Draft the reading from evidence

Run:

```bash
python3 {baseDir}/scripts/render_report.py --input /tmp/bazi-analysis.json --output /tmp/bazi-report.md
```

Use the rendered briefing to write the user-facing reading. Keep these sections separate:

- `Chart facts`: plain chart data and boundary notes
- `Interpretation`: Zi Ping reasoning tied to the evidence pack
- `Luck-cycle notes`: major timing themes only if gender and time quality are sufficient
- `Uncertainty`: what could change with better birth data or a different late-Zi convention

### 6. Apply guardrails before sending

Read [references/output-style-and-guardrails.md](./references/output-style-and-guardrails.md) before finalizing. Then verify all of the following:

- every important conclusion can be traced to a chart fact or a stated rule
- no alternate chart result is presented as if it were certain
- no health, death, disaster, or legal claims are stated as certainty
- no modern counseling advice is disguised as classical doctrine
- no unsupported use-god claim appears without the structure analysis that justifies it

### 7. Regress the workflow after rule changes

Run:

```bash
python3 {baseDir}/scripts/run_casebook.py
```

Read [references/casebook.md](./references/casebook.md) when adding new heuristics or calendar logic. Use the casebook to check that late-Zi handling, solar-term warnings, DST handling, and unknown-time guardrails still behave as expected.

### 8. Export review bundles for human audit

For a single case:

```bash
python3 {baseDir}/scripts/export_review_bundle.py --input /tmp/case.json --output-dir /tmp/bazi-review-bundles
```

For a manifest of cases:

```bash
python3 {baseDir}/scripts/run_review_manifest.py --manifest /tmp/review-manifest.json --output-dir /tmp/bazi-review-bundles
```

Read [references/review-workflow.md](./references/review-workflow.md) before using these tools. They are for human review, source comparison, and disagreement tracking after the mechanical pipeline has already run.

After reviewers fill in `review-verdict.json`, summarize the batch with:

```bash
python3 {baseDir}/scripts/summarize_review_verdicts.py --root-dir /tmp/bazi-review-bundles
```

### 9. Register real cases for continuous improvement

After a reviewed case has real follow-up observations, register it as a learning record:

```bash
python3 {baseDir}/scripts/register_learning_record.py --bundle-dir /tmp/bazi-review-bundles/case-folder --observation /tmp/observation.json --output-dir /tmp/bazi-learning-records
```

Then summarize the learning corpus with:

```bash
python3 {baseDir}/scripts/summarize_learning_records.py --root-dir /tmp/bazi-learning-records
```

Read [references/continuous-improvement.md](./references/continuous-improvement.md) before doing this. Use real cases to improve the skill only after the review bundle and reviewer verdict are already in place.

### 10. Learn automatically from runtime sessions

Attach follow-up feedback to a runtime session:

```bash
python3 {baseDir}/scripts/register_session_feedback.py --session-dir /tmp/bazi-sessions/session-id --feedback /tmp/feedback.json
```

Convert eligible sessions into learning records:

```bash
python3 {baseDir}/scripts/auto_register_learning_records.py --sessions-dir /tmp/bazi-sessions --output-dir /tmp/bazi-learning-records
```

Generate automatic improvement proposals:

```bash
python3 {baseDir}/scripts/generate_improvement_proposals.py --root-dir /tmp/bazi-learning-records
```

Or run the whole learning cycle in one step:

```bash
python3 {baseDir}/scripts/run_autonomous_improvement_cycle.py --sessions-dir /tmp/bazi-sessions --learning-dir /tmp/bazi-learning-records --reports-dir /tmp/bazi-improvement-reports
```

Use [references/session-feedback.example.json](./references/session-feedback.example.json) as the feedback schema. This path is meant for full automation after a reading is delivered.

## Interpretation rules

- Keep Zi Ping as the default theory stack.
- Let month command and seasonal context anchor the reading.
- Use element counts only as a rough signal; they never replace rooting,透干, or structure.
- Discuss ten gods only after the structural pass.
- Treat luck cycles as modifiers of the natal chart, not as independent fortune-telling.
- If the chart is borderline, present the competing readings and explain what additional birth data would resolve them.

## Resources

- [references/ziping-core.md](./references/ziping-core.md): default analysis order and theory boundaries
- [references/autonomous-runtime.md](./references/autonomous-runtime.md): production path for fully automatic sessions, feedback capture, and proposal generation
- [references/calendar-boundaries.md](./references/calendar-boundaries.md): time-quality checks, late-Zi handling, and solar-term cautions
- [references/true-solar-time.md](./references/true-solar-time.md): longitude-based apparent solar time review and comparison rules
- [references/output-style-and-guardrails.md](./references/output-style-and-guardrails.md): response structure, caution language, and prohibited overclaims
- [references/casebook.md](./references/casebook.md): regression cases for late-Zi, solar-term, DST, and missing-time scenarios
- [references/review-workflow.md](./references/review-workflow.md): how to export single-case and batch review dossiers
- [references/review-verdict-schema.md](./references/review-verdict-schema.md): structured reviewer verdict fields and aggregation rules
- [references/review-manifest.example.json](./references/review-manifest.example.json): example manifest schema for batch review bundles
- [references/continuous-improvement.md](./references/continuous-improvement.md): how reviewed real cases become learning records and backlog items
- [references/improvement-cycle.md](./references/improvement-cycle.md): one-shot autonomous learning cycle and report outputs
- [references/learning-record.example.json](./references/learning-record.example.json): example observation payload for registering a real case
- [references/session-feedback.example.json](./references/session-feedback.example.json): example feedback payload for the autonomous runtime pipeline

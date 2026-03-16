# Review Workflow

Use this file when you want to compare generated readings against curated examples, classical notes, or user feedback.

## Goal

The purpose is not to declare a chart objectively correct. The purpose is to make disagreements visible and traceable:

- did the calendar handling differ?
- did the chart boundary differ?
- did the structure candidate feel wrong?
- did the useful-god candidate feel too strong?
- did the briefing hide uncertainty?

## Single-case review

Prepare a JSON input with the same fields used by the normal workflow, then run:

```bash
python3 {baseDir}/scripts/export_review_bundle.py --input /tmp/case.json --output-dir /tmp/bazi-review-bundles
```

This creates a dossier folder containing:

- `input.json`
- `normalized.json`
- `chart.json` when the workflow can proceed
- `analysis.json` when the workflow can proceed
- `report.md` when the workflow can proceed
- `review-notes.md`
- `review-verdict.json`

## Batch review

Create a manifest JSON and run:

```bash
python3 {baseDir}/scripts/run_review_manifest.py --manifest /tmp/review-manifest.json --output-dir /tmp/bazi-review-bundles
```

Use batch review when you want to compare multiple public examples, classic cases, or user correction reports.

## Structured verdicts

Fill in `review-verdict.json` after reading the dossier. See [review-verdict-schema.md](./review-verdict-schema.md) for the field meanings.

After several verdicts are filled in, summarize them with:

```bash
python3 {baseDir}/scripts/summarize_review_verdicts.py --root-dir /tmp/bazi-review-bundles
```

## What reviewers should check

- Did the workflow stop when the birth data was too weak?
- Did civil time, late-Zi handling, solar-term handling, or solar-time review change the chart?
- Do the structure candidates feel plausible under the chosen Zi Ping stack?
- Are the useful-god candidates clearly marked as provisional?
- Does the final briefing separate chart facts from interpretation?

## What to do with disagreements

- If the disagreement is mechanical, add or update a regression case.
- If the disagreement is interpretive, tighten the review notes or structure guidance before changing code.
- If the disagreement depends on school choice, keep both views visible and do not present one as certain.

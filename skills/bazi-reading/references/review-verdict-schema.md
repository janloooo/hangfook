# Review Verdict Schema

Use this file when filling in `review-verdict.json` inside a review bundle.

## Purpose

`review-verdict.json` is the structured companion to `review-notes.md`. Use it to record decisions in a format that can be aggregated across many reviewed cases.

## Key fields

- `review_status`: use `pending`, `approved`, `revise`, or `manual-only`
- `mechanics_review.calendar_handling`: note whether the calendar mechanics feel correct
- `mechanics_review.boundary_handling`: note whether late-Zi, solar-term, DST, and solar-time warnings are sufficient
- `structure_review.best_candidate`: record the strongest structure candidate after review
- `structure_review.candidate_alignment`: use `aligned`, `partially-aligned`, or `misaligned`
- `useful_god_review.ordering_alignment`: use `aligned`, `partially-aligned`, or `misaligned`
- `recommended_action.decision`: use `pending`, `keep`, `adjust-heuristics`, or `manual-only`
- `recommended_action.add_regression_case`: set to `true` if the case should become a regression test

## Suggested reviewer conventions

- If the chart mechanics are wrong, prefer `recommended_action.decision = "adjust-heuristics"` and explain which layer failed.
- If the mechanics are fine but the interpretation is school-dependent, prefer `manual-only`.
- If the dossier looks acceptable but still provisional, `approved` is fine as long as the uncertainty language is strong enough.

## Aggregation

After reviewers fill in verdict files, run:

```bash
python3 {baseDir}/scripts/summarize_review_verdicts.py --root-dir /tmp/bazi-review-bundles
```

Use the summary to find:

- cases still pending review
- cases pointing to heuristic changes
- cases worth turning into regression tests

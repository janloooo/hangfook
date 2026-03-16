# Continuous Improvement

Use this file when you want the skill to learn from real cases without letting a few anecdotes silently rewrite the rules.

## Principle

Do not let the skill auto-edit itself from raw user feedback. Use a gated loop:

1. collect a real case
2. export a review bundle
3. record a structured reviewer verdict
4. register a learning record after follow-up outcomes are known
5. summarize the learning corpus
6. decide which heuristic or regression case to update

For a fully automated production flow, replace steps 2-4 with the autonomous runtime path from [autonomous-runtime.md](./autonomous-runtime.md), then review the generated improvement proposals before changing rules.

## Registering a real case

After a bundle has been reviewed and you have real-world follow-up observations, prepare an observation JSON and run:

```bash
python3 {baseDir}/scripts/register_learning_record.py --bundle-dir /tmp/bazi-review-bundles/case-folder --observation /tmp/observation.json --output-dir /tmp/bazi-learning-records
```

Use [learning-record.example.json](./learning-record.example.json) as a starting point.

## Summarizing the learning corpus

Run:

```bash
python3 {baseDir}/scripts/summarize_learning_records.py --root-dir /tmp/bazi-learning-records
```

Use the summary to identify:

- cases with `partial` or `miss` outcomes
- cases already marked `adjust-heuristics`
- cases worth promoting to the regression casebook

## Guardrail

Real cases improve the skill only when:

- the birth data is trustworthy enough
- the follow-up observation is specific enough
- the review verdict is already filled in
- the change is generalized into a rule or a regression test, not just memorized as a one-off anecdote

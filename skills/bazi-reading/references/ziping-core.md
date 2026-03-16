# Zi Ping Core

Use this file when interpreting the structured evidence pack from `evaluate_chart.py`.

## Default stack

- Treat the skill as a `Zi Ping / Four Pillars` workflow.
- Use `day master` as the center of the natal chart.
- Let `month command` set the seasonal context before any personality or fortune claim.
- Read `rooting`, `visible stems`, `hidden stems`, and `transforming relationships` before jumping to `ten gods`.
- Treat `useful god` decisions as late-stage conclusions, not as opening assumptions.

## Reading order

1. Check chart quality first.
2. Confirm the day master and its five-element family.
3. Judge the month branch and seasonal qi.
4. Check whether the day master has root or resource support in the branches.
5. Check which stems are visible and whether they reinforce or drain the day master.
6. Look for clashes, combinations, harms, and repeated patterns.
7. Decide whether the chart leans toward support-heavy, drain-heavy, or mixed.
8. Only then discuss ten gods, career themes, relationship themes, or timing.

## Practical rules

- Do not use raw element counts as the final strength verdict.
- Do not skip the month branch just because the visible stems look obvious.
- Do not describe a `useful god` unless the chart structure and support pattern have already been explained.
- Treat branch roots as more important than decorative labels such as Na Yin.
- If the primary and alternate late-Zi charts differ, explain both before committing to one.

## What the rule engine can and cannot do

The starter scripts extract stable facts and heuristic signals:

- pillars
- hidden stems
- ten-god labels
- visible/hidden element weights
- obvious stem and branch relations
- a precheck for support vs drain
- month-command hidden-stem sequence
- structure candidates tied to month command and common combined patterns
- support-balance useful-god candidates

The scripts do not settle every interpretive dispute. The final reasoning still needs a disciplined Zi Ping pass that can say:

- whether the month command truly dominates
- whether apparent support is real support or trapped support
- whether a combination transforms or merely signals contact
- whether a useful-god claim is justified

## Output discipline

Separate every statement into one of these buckets:

- `Chart fact`: directly visible in the chart or script output
- `Strong inference`: classical-style conclusion with clear evidence
- `Tentative inference`: plausible but sensitive to chart boundary or school choice

Prefer language such as `the chart suggests`, `this reading leans toward`, or `this depends on the late-Zi convention` when the evidence is mixed.

## Structure guidance

- Treat `月令主气` as the first structure clue.
- If the month-command major qi is visibly透干, it deserves more weight than a secondary藏干 that merely appears elsewhere.
- If the month-command major qi is `比肩` or `劫财`, do not rush to name a regular eight-pattern格. Explain that this is a non-standard month-command situation and continue with the whole-chart pass.
- Treat combined patterns such as `官印相生`, `杀印相生`, `食神制杀`, `食神生财`, `伤官佩印`, and `伤官生财` as candidates only. They must still agree with the month-command reading.

## Useful-god guidance

- The rule engine now emits `useful_god_candidates`, but they are only support-balance candidates.
- Do not present them as final用神 if the structure candidate is unstable or the chart sits on a boundary.
- If the user asks for a stronger用神 claim, explain the evidence and the remaining uncertainty instead of pretending the result is settled.

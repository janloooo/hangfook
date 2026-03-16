# Calendar Boundaries

Use this file when the birth data quality is not obviously clean.

## Required input standard

- Ask for the `Gregorian` birth date.
- Ask for the local birth time as recorded, not converted by memory.
- Ask for birthplace and timezone.
- Ask for longitude in decimal degrees when the user wants maximum timing accuracy or the birthplace is far from the timezone meridian.
- Ask whether the time is exact, approximate, or unknown.
- Ask for gender only if luck-cycle timing is requested.

## Fixed conventions for this skill

- Use `solar terms` to determine the month pillar.
- Use `sect=2` as the primary day-boundary convention.
- For births between `23:00` and `23:59`, compute an alternate `sect=1` chart and compare before finalizing.

This keeps one default convention while still showing where a different late-Zi school would change the reading.

## When to slow down

Treat the chart as provisional when any of these conditions hold:

- birth time is approximate
- birth time is unknown
- birth time is in the late-Zi hour
- birth time is close to a solar-term boundary
- timezone is missing or guessed
- the birthplace might have DST implications
- longitude is present and the apparent solar time crosses an hour-pillar or late-Zi boundary

## Solar-term caution

The month pillar changes by solar terms, not by the lunar month number. A chart that sits near a solar term can shift month pillar if the recorded birth time is off. When the chart is within a narrow window of the previous or next solar term:

- say so explicitly
- avoid strong month-command conclusions
- request a more exact time if the user wants a stronger reading

In this starter workflow, treat `within 24 hours of a solar term` as a visible caution flag and `within 6 hours` as an especially sensitive boundary.

## Time uncertainty policy

- If time is `unknown`, do not present a full eight-character reading as certain.
- If time is `approximate`, say which parts remain stable and which parts may shift.
- If the hour pillar is unstable, keep relationship and timing claims modest.
- Never conceal that a late-Zi alternate chart changes the day pillar.
- If longitude-based apparent solar time changes the hour pillar, compare civil and solar-time charts before finalizing.

## Suggested user-facing phrasing

- `Your chart is close to a solar-term boundary, so the month pillar depends on the recorded time being accurate.`
- `Because the birth time falls in late Zi, I checked both common day-boundary conventions.`
- `The year, month, and day framework is fairly stable here, but the hour-based details should be treated as provisional.`

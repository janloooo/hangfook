# True Solar Time

Use this file when longitude is available and the user wants maximum timing accuracy.

## Why it matters

Civil clock time follows the legal timezone. Apparent solar time follows the sun at the birthplace. In many charts the difference is too small to matter, but in wide timezones or DST periods it can push the birth time across:

- an hour-pillar boundary
- the late-Zi boundary
- a calendar-day boundary in extreme cases

When that happens, compare the civil chart and the solar-time chart before settling hour-sensitive conclusions.

## How this starter workflow uses it

- Civil time remains the default chart basis.
- If longitude is provided, the workflow computes an apparent solar-time candidate.
- If that candidate changes the shichen or late-Zi status, the workflow marks the chart as `provisional` and generates a solar-time comparison chart.
- The final reading must mention the difference before making hour-sensitive claims.

## Formula note

This starter workflow uses a NOAA-style equation-of-time approximation together with the longitude correction:

- apparent solar offset in minutes = `equation_of_time + 4 * longitude - 60 * utc_offset_hours`

This is an engineering approximation for workflow review, not a claim that all BaZi schools require solar time.

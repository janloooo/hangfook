# Autonomous Runtime

Use this file when the skill should run fully automatically for end users while still collecting data for later improvement.

## Runtime path

Run a session with:

```bash
python3 {baseDir}/scripts/run_autonomous_session.py --input /tmp/case.json --sessions-dir /tmp/bazi-sessions
```

This creates a session folder with:

- `input.json`
- `normalized.json`
- `chart.json` when available
- `analysis.json` when available
- `report.md` when available
- `session-meta.json`

## Feedback path

Attach feedback after the user provides real-world follow-up:

```bash
python3 {baseDir}/scripts/register_session_feedback.py --session-dir /tmp/bazi-sessions/session-id --feedback /tmp/feedback.json
```

Then convert eligible sessions into learning records:

```bash
python3 {baseDir}/scripts/auto_register_learning_records.py --sessions-dir /tmp/bazi-sessions --output-dir /tmp/bazi-learning-records
```

Finally generate automatic improvement proposals:

```bash
python3 {baseDir}/scripts/generate_improvement_proposals.py --root-dir /tmp/bazi-learning-records
```

## Design rule

Do not block a live reading on human review. The autonomous runtime should always complete the reading path first. Feedback, learning, and proposal generation happen afterwards.

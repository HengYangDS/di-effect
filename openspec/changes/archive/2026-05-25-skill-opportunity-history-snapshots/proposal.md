# Proposal: Skill Opportunity History Snapshots

---

## Status

- State: active
- Owner: skill-portfolio-governance
- Created: 2026-05-25

---

## Summary

Make `di-effect repo opportunity skill-scan` publish a timestamped JSON history snapshot whenever it
writes the current skill-opportunity report. The scanner already treats
`var/artifacts/skills/history/**` as governed retained evidence, but the command currently has no
producer for that history lane.

---

## Why

Skill discovery needs retained evidence that survives beyond the latest generated report and
provider chat. The current implementation can read historical skill-opportunity snapshots, but a
normal `skill-scan` run only writes `opportunities.json` and `opportunities.md`.

That creates a one-sided loop: the evidence miner has a history input, while the scanner does not
materialize the matching history output. The smallest fix is to write one ignored, timestamped
history JSON snapshot on non-check scanner runs and leave `--check` purely read-only.

---

## What Changes

- Add a history snapshot write after successful non-check `skill-scan` artifact writes.
- Keep `skill-scan --check` read-only and free of history side effects.
- Add unit coverage for both write and check behavior.
- Document the requirement in `agent-surface-contracts`.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-opportunity-discovery; reuse=extend; change=skill
  opportunity scanner writes retained history snapshots for non-check runs; facet:surface=skills

---

## Non-Goals

- No new skill.
- No new evidence taxonomy.
- No recursive mining of live `opportunities.json` or `opportunities.md`.
- No requirement that history snapshots become tracked files.

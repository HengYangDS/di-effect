# Proposal: Remote CI Scheduler Skill Evidence

---

## Status

- State: active
- Owner: skill-portfolio-governance
- Created: 2026-05-25

---

## Summary

Route retained remote CI scheduler and retry residuals into the existing CI runtime parity skill
instead of leaving them as chat-local closeout memory.

---

## Why

Recent remote GitLab verification showed pipelines that remained in `created` until an explicit
retry moved them forward. The CI runtime parity skill already owns this subject, but `skill-scan`
has no bounded structured evidence path for this provider-scheduler residual.

Without that path, a repeated hosted CI scheduler issue can disappear after the chat turn ends, or
be misread as a reason to invent a new skill. The smaller fix is to let retained remote CI evidence
point back to the existing primary skill owner.

---

## What Changes

- Mine `var/evidence/ci/remote-pipelines.events.jsonl` as structured remote CI evidence.
- Emit an existing-skill opportunity row for remote CI scheduler or manual-retry residuals.
- Preserve source details through skill task projection.
- Prove that GitLab `created` or manual retry residuals activate the CI runtime parity skill.
- Document the retained evidence shape in the existing skill evolution and CI parity references.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-opportunity-discovery; reuse=extend; change=remote CI
  scheduler residual evidence routes to the existing CI runtime parity skill owner;
  facet:surface=skills

---

## Non-Goals

- No new skill.
- No new routing registry.
- No GitLab API polling in `skill-scan`.
- No automatic remote retry command.

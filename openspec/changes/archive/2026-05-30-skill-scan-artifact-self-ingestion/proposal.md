# Proposal: Skill Scan Artifact Self-Ingestion Guard

---

## Why

`skill-scan` writes bounded history snapshots under `var/artifacts/skills/history/` so the skill
portfolio can learn from recent discovery evidence. A repeated local check exposed a self-ingestion
loop: the scanner read a generated `opportunities_*.json` snapshot, saw the already-rendered text
`matched=gitlab-project-surface:changelog:missing`, and emitted a fresh GitLab project-surface
opportunity from its own prior report.

That is not retained external evidence. It is a generated projection of an already-classified row,
so treating it as a new existing-skill residual makes `skill-scan --check` unstable and inflates
known residual posture.

---

## What Changes

In scope:

- Keep recent skill history snapshots available for meta-skill discovery evidence.
- Stop classifying generated skill opportunity history snapshots as textual existing-skill residual
  evidence.
- Add a regression test for the GitLab project-surface self-ingestion path.
- Clarify the agent-surface contract for generated skill opportunity history.

Out of scope:

- Removing skill history snapshots.
- Changing remote CI retained evidence parsing.
- Changing GitLab project-surface classification for real retained evidence under `var/evidence`.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-opportunity-evidence; reuse=extend; change=generated
  skill opportunity history snapshots remain usable for meta-skill learning but MUST NOT replay
  already-rendered existing-skill residual rows as new evidence; facet:surface=skills;
  facet:lifecycle=validation

---

## Impact

- Affected code:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_evidence.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_skill_history_evidence.py`

- Affected spec:

  - `openspec/specs/agent-surface-contracts/spec.md`

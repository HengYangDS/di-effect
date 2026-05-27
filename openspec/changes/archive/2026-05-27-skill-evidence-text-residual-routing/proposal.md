# Proposal: Skill Evidence Text Residual Routing

---

## Why

Retained execution evidence already drives skill evolution, but not every concrete residual arrives
as a structured CI or hook timing row. Local prose-gate duplication, GitLab project-surface gaps,
and singular Chronicle note fields can appear as ordinary retained text and still need to route to
existing owners. If those signals stay invisible, agents fall back to chat memory or create new
skills for problems the portfolio already owns.

The storage audit also shows an MCP smoke event JSONL path that is small in the 2026-05-27 evidence
set but semantically the same bounded MCP event stream family. If it grows, the scanner would
misclassify a known stream as an unclassified projection candidate.

---

## What Changes

In scope:

- Route textual Vale/prose duplicate-output residuals to `di-effect-quality-gate-triage`.
- Route textual GitLab project-surface gaps to `di-effect-repo-infrastructure-governance`.
- Include singular Chronicle `note` fields in bounded skill-evidence text projection.
- Classify nested MCP smoke event JSONL streams as known bounded MCP event streams.
- Add focused scanner tests and proof cases for the new evidence paths.

Out of scope:

- Adding a new skill, registry, datastore, or parser API.
- Replacing JSONL, Vale, GitLab hosted CI, or the current proof ledger format.
- Mutating GitLab project settings or remote Wiki state in this change.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-evidence-routing; reuse=extend; change=textual
  existing-skill residuals and known MCP smoke event streams stay routed to existing owners;
  facet:surface=skills

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_evidence.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/evidence/chronicle.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/evidence/storage.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/`
  - `.config/tooling/repo/skill_proofs.toml`

- Interfaces, migrations, or operational risks:

  - `di-effect repo opportunity skill-scan` gains narrower existing-owner evidence rows for retained
    text; existing clean scans remain clean unless retained evidence contains a live residual.
  - Storage audit remains read-only and uses stable size classes for bounded streams.

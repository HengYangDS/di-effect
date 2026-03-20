---
id: CHG-20260320-gitlab-compat-profile-doc-scope
status: accepted
owner: unassigned
date: 2026-03-20
summary: Reduce external gitlab-first surface in MCP usage docs while keeping compatibility profile in internal policy and tests.
links:
  spec:
  decision:
ssot_refs: []
---

# GitLab Compatibility Profile Doc Scope

## Summary

- Updated MCP usage docs to keep `agentic-team-gitlab` as the primary public profile path.
- Reduced direct `gitlab-first` exposure in user-facing docs and skills guidance.
- Kept compatibility profile references in assembly, checks, and tests unchanged.

---

## Why

- Align public guidance with the single recommended GitLab profile.
- Keep compatibility behavior available for migration and validation gates.
- Reduce residual legacy profile naming in user-facing surfaces.

---

## Validation

- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Impacted Modules

- tools/mcp/README.md
- skills/di-effect-mcp-profile-ops/SKILL.md
- skills/di-effect-mcp-profile-ops/references/profile_reference.md

---

## Spec Delta

- None (documentation and guidance scope only).

---

## Risks

- Low: migration users may need to consult assembly/tests for legacy compatibility profile details.

---

## Rollback

- Restore explicit compatibility profile naming in public MCP docs and skill references.

---

## Migration Notes

- Keep compatibility profile handling in assembly/checks/tests until explicit retirement wave.
- Public guidance remains `agentic-team-gitlab` first; compatibility usage is internal-only.

---

## Evidence

- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`

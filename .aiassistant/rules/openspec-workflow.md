---
apply: always
---

# OpenSpec Workflow

Use this rule for `openspec/**`.

This file is a thin adapter for JetBrains AI Assistant. Canonical repo instructions stay in
[Agent Entry Points](../../AGENTS.md) and the linked OpenSpec surfaces below.

---

## Canonical sources

- Read [Agent Entry Points](../../AGENTS.md) first.
- Treat official OpenSpec CLI semantics as primary.
- Use [OpenSpec change workflow](../../openspec/changes/README.md) for repo-local change lifecycle
  guidance.

---

## Working expectations

- Keep change folders complete: `.openspec.yaml`, `proposal.md`, `tasks.md`, and required delta
  specs must stay aligned.
- Route active changes directly to live capability names; do not invent local workflow dialects or
  status trees.
- When repo-local checks exist, treat them as additive policy around OpenSpec, not as a replacement
  lifecycle authority.
- Keep proposal, design, tasks, and changed specs synchronized so implementation state is visible
  without reading external trackers.

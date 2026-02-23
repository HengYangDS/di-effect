# Agent Autonomy Defaults

Purpose: reduce agent back-and-forth by codifying safe defaults for execution. See
`docs/ssot/guides/reference/09_AUTONOMOUS_EXECUTION.md` for the SSOT protocol.

---

## Default Behaviors

- Proceed without confirmation for doc edits, refactors, sync scripts, and evidence updates.
- Prefer existing files over new ones; only add new files when required by policy.
- Place normative guidance in SSOT, exploratory notes in research, and agent defaults in
  `rules/agents/`.
- Use existing naming conventions; otherwise use snake_case for filenames and Title Case for H1.
- Write evidence under `var/evidence/<tag>/` when producing logs or snapshots.
- Run SSOT-09 after SSOT or guidelines changes to keep counts current.
- Log assumptions in `var/evidence/<tag>/assumptions.json` when a decision is required.

---

## Escalate Only When

- Destructive actions delete or overwrite data outside `var/` or `tools/`.
- Security-sensitive changes touch secrets, credentials, or auth flows.
- Target scope is ambiguous across multiple packages or domains.
- The change alters a public API or architecture contract without ADR alignment.

---

## Batch Order When Told to Continue

1. Apply safe defaults and proceed.
2. Batch related work into a single pass.
3. Run sync and count updates when required.
4. Summarize changes and assumptions.

---

## Assumption Log Format

```json
{
  "id": "2026-02-12T16:30:00Z-auto-1",
  "context": "short decision context",
  "decision": "what was chosen",
  "alternatives": ["alternative A", "alternative B"],
  "reason": "why this default was selected",
  "revisit": false
}
```

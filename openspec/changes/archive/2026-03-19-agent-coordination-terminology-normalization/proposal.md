---
id: CHG-20260319-agent-coordination-terminology-normalization
status: accepted
owner: unassigned
date: 2026-03-19
summary: Normalize legacy-control-plane-centric wording in active control-plane MCP and profile docs to neutral agent coordination terms.
links:
  spec:
  decision:
ssot_refs: []
---

# Agent coordination terminology normalization

---

## Summary

- Rename active profile docs/comments from `legacy control-plane v2` to neutral `agentic` wording under
  `.config/tooling/agents/profiles/`.

- Update MCP surface descriptions to use `agent coordination` wording in:
  `tools/mcp/README.md`, packaged `mcp.json`, and generated `mcp.example.json`.

- Update CI README phrasing for opportunity task sync from `legacy control-plane v2 tasks` to
  `control-plane tasks`.

---

## Why

- Reduce legacy control-plane-specific language in active operational entrypoints.
- Keep docs/config narrative aligned with provider-agnostic control-plane direction.
- Preserve command behavior while improving semantic clarity for future provider swaps.

---

## Validation

- `python -m scripts.sync.sync_mcp_examples.py --check`
- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Impacted Modules

- [.config/tooling/agents/profiles/README.md](../../../../.config/tooling/agents/profiles/README.md)
- [.config/tooling/agents/profiles/interactive.toml](../../../../.config/tooling/agents/profiles/interactive.toml)
- [.config/tooling/agents/profiles/supervised.toml](../../../../.config/tooling/agents/profiles/supervised.toml)
- [.config/tooling/agents/profiles/unattended.toml](../../../../.config/tooling/agents/profiles/unattended.toml)
- [tools/mcp/README.md](../../../../tools/mcp/README.md)
- [tools/mcp/mcp.example.json](../../../../tools/mcp/mcp.example.json)
- [packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.json](../../../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.json)
- [.config/ci/README.md](../../../../.config/ci/README.md)

---

## Spec Delta

- None (terminology normalization only; no command/runtime behavior changes).

---

## Risks

- Low: text-only updates plus CLI help/docstring wording refresh.

---

## Rollback

- Revert this change file commit to restore prior wording.

---

## Migration Notes

- Operator scripts and command names are unchanged.
- Only wording and descriptions are normalized; no config keys were renamed.

---

## Evidence

- `python -m scripts.sync.sync_mcp_examples.py --check`
- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`

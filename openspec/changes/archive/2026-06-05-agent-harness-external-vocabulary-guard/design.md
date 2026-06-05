# Design: agent-harness-external-vocabulary-guard

---

## Boundary

The check enforces a boundary between external research vocabulary and agent activation authority.
It does not judge external projects globally and does not rewrite local OpenSpec, MCP, skills, or
task-worktree semantics.

---

## Target Selection

The checker reads `docs/_meta/agent_harness_surface_map.json` and selects canonical paths from these
surface families:

- `agent-entrypoints`
- `active-directives`

Those paths are the active agent-facing authority surfaces where imported external workflow
vocabulary would become operational instruction.

---

## Term Selection

The checker reads `external_reference_models` and builds forbidden terms from references whose id is
not also a local `surface_families` id.

This intentionally skips `mcp`, because MCP is both an external protocol reference and a local
projection surface in this repository. It also avoids banning `OpenSpec` by itself because
repo-local OpenSpec is normative here; only external forms such as `OpenSpec upstream` are guarded.

---

## Non-Goals

- Do not scan research dossiers or archived OpenSpec changes.
- Do not ban evidence mentions in OpenSpec rationale.
- Do not add a new command-plane surface.
- Do not promote external analogue projects into a repo vocabulary registry.

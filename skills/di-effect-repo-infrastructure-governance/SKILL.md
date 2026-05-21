---
name: di-effect-repo-infrastructure-governance
description: Govern di-effect repository infrastructure surfaces such as `.config/`, CI templates, `.githooks/`, root project files, bootstrap files, `system/`, `resources/`, and host wrapper roots. Use when work changes repo infrastructure or governance wiring outside the main package/runtime surfaces.
---

# DI Effect Repo Infrastructure Governance

---

## Overview

Use this skill when a change lands on repository baseline surfaces that define how the repo boots,
routes, validates, or projects itself.

---

## Workflow

1. Resolve the authority surface before editing.
1. Use the surface map in [references/surface_map.md](references/surface_map.md) when classifying
   owner/projection boundaries or selecting validation gates.
1. Treat tracked config, CI, and root project files as executable governance surfaces rather than
   incidental scaffolding.
1. If a host wrapper root such as `.aiassistant/`, `.github/`, or `.gitlab/` changes, update the
   canonical tracked source first and keep projections synchronized in the same slice.
1. Keep owner and projection surfaces aligned.
1. When a file is derived from a policy table, template, or registry, edit the owner surface and
   regenerate or re-sync the projection in the same change.
1. Preserve repo baseline invariants.
1. Do not add new top-level roots, config islands, or wrapper-only conventions when an existing
   governed surface already owns the concern.
1. Validate before closure.
1. Run `di-effect control-plane check skill-activation --working-tree-scope`.
1. If module-layout, public API registry, exception budget, hooks, or pre-commit policy changes, run
   the dedicated governance checks before broad policy.
1. For module-layout governance changes, prove the full front door:
   `di-effect repo normalize module-layout --all`,
   `DI_EFFECT_MODULE_LAYOUT_FULL=1 di-effect repo check layout module-layout --no-cache`, and
   `di-effect repo check layout governed-python`, plus
   `di-effect repo check layout python-blank-lines`.
1. Run the minimum changed-scope policy lane required by the touched baseline surface.
1. Capture exact evidence.
1. Report owner surfaces edited, projections synchronized, and validation commands executed.

---

## Decision Rules

- If code under [`packages/`](../../packages/), command-plane entries, [`tests/`](../../tests/),
  [`tools/`](../../tools/README.md), or [`examples/`](../../examples/README.md) changes materially,
  also use `$di-effect-code-change-implementation`.
- If docs or rules are the primary surface, also use `$di-effect-knowledge-surface-governance`.
- If the change hits control-plane, MCP, or quality-gate surfaces, keep those more specific skills
  first and use this skill as the repo-baseline fallback.
- Treat `.pre-commit*`, `.githooks/`, `rules/lint/module_layout.schema.json`, and
  `.config/tooling/repo/*budget*` as front-door enforcement surfaces, not documentation.
- Treat module-layout docs, agent directives, schema, normalizer, checker, and command registry as
  one SSOT bundle; do not update one without checking the others for stale guidance.
- Stop when a projection root changes without identifying the tracked owner surface that regenerates
  or justifies it.

---

## References

- Repo infrastructure surface map and validation matrix:
  [references/surface_map.md](references/surface_map.md)

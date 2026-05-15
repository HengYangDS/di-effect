# Design: render-transition-profile-template

---

## Context

Current documentation evidence:

- `openspec/specs/kernel/spec.md` requires a public experience around profiles, packs, explicit run
  modes, proof posture, and evidence.
- `openspec/specs/kernel/spec.md` requires the pack catalog to expose both governance and
  capability pack manifests as discovery-only output.
- `openspec/specs/kernel/spec.md` requires shared transition profile explanation for both rails.

Current code evidence:

- `di_effect_tooling.repo.transition_packs.catalog.iter_transition_pack_entries` is the current
  pack lookup surface.
- `di_effect_contracts.repo.transitions.runtime.context.profiles.build_transition_profile` is the
  shared profile constructor.
- `di_effect_tooling.repo.transition_packs.explain.explain_profile_path` consumes shared profile
  JSON and uses `metadata.pack.id` for pack selection.

---

## Goals / Non-Goals

**Goals:**

- Let users start from `--pack` rather than remembering the profile JSON shape.
- Keep templates static, deterministic, and token-light.
- Make generated templates immediately consumable by `explain-profile`.
- Keep the command stdout-only so no file mutation or workspace policy is involved.

**Non-Goals:**

- No file writing option in this slice.
- No pack execution or proof execution.
- No new schema beyond the existing `TransitionProfile` JSON projection.

---

## Decisions

- Add a tooling-owned `templates.py` beside catalog/explain because this is command-plane
  presentation over existing contracts.
- Use catalog lookup for pack identity; do not duplicate pack constants.
- Emit JSON by default. Summary output can show the same compact fields for terminal inspection.
- Include `metadata.pack.id` and `metadata.template.schema_version` so the output is self-describing
  and explainable without extra CLI flags.
- Use conservative placeholders only where a pack cannot know user-specific subjects or commands.

---

## Risks / Trade-offs

- Placeholders are not runnable proof commands. The command names the output as a template and does
  not imply execution support.
- Some packs have no proof/evidence defaults. The template preserves that truth rather than
  inventing proof ids.

---

## Migration Plan

- Add template payload builder and summary renderer.
- Add CLI and command-plane route.
- Add focused unit tests and archive the OpenSpec change after validation.

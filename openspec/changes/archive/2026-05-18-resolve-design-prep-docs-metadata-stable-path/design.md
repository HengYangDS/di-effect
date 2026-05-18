# Design: resolve-design-prep-docs-metadata-stable-path

---

## Context

The design-prep triage report has three open docs metadata control paths. Only
`docs/_meta/stable_paths.toml` has a narrow, evidence-complete rejection case: the retained quarry
version removes current directive-related stable paths that the active agent entrypoint requires.

`docs/_meta/collections.toml` and `docs/_meta/redirects.toml` contain broader navigation and redirect
changes. They may include useful future work, but their blast radius is too large for this exact
resolution.

---

## Goals / Non-Goals

**Goals:**

- Close only the directive-regressing stable-path metadata variant.
- Preserve the current directive stable paths in `dev`.
- Leave broader DocOS navigation and redirect metadata queued.

**Non-Goals:**

- Absorb the retained stable-path file.
- Judge all docs metadata quarry changes as stale.
- Change DocOS generator code or metadata schemas.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Active change folder under `openspec/changes/`.
  - Capability delta for `control-plane-coordination`.
  - Official archive workflow for closeout.

- Repo-local extensions retained:

  - `.config/tooling/repo/design_prep_resolutions.toml` as the tracked resolution policy.
  - Design-prep terminal and triage commands as read-only accounting surfaces.

- Rejected parallel workflow:

  - Do not add a DocOS-metadata-specific resolution ledger. The exact-path resolution mechanism is
    already sufficient.

---

## Decisions

- Use an exact `path` selector for `docs/_meta/stable_paths.toml` so the decision does not affect
  the neighboring `collections.toml` and `redirects.toml` entries.
- Mark the path `rejected` because the quarry variant removes active directive stable paths.
- Route the spec delta to `control-plane-coordination` because the behavior is retained-quarry
  terminal accounting, not DocOS schema behavior.

---

## Risks / Trade-offs

- Risk: some unrelated stable-path wording in the quarry file could be useful.
  Mitigation: reject only direct absorption; future work can still mine individual ideas as explicit
  changes with current directive paths preserved.
- Risk: docs metadata bucket remains partially open.
  Mitigation: keeping `collections.toml` and `redirects.toml` open is intentional until their larger
  navigation and redirect deltas are reviewed.

---

## Migration Plan

- Add the exact-path resolution.
- Update terminal absorption documentation.
- Validate OpenSpec and design-prep resolution, terminal, and triage reports.
- Archive the change through the official workflow.

---

## Open Questions

- None.

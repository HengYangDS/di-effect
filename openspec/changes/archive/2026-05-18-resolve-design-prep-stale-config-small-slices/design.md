# Design: resolve-design-prep-stale-config-small-slices

---

## Context

The config-policy triage bucket has 20 open retained design-prep paths. This change handles only
five paths where current `dev` provides direct evidence:

- the retired `.config/tooling/agents/team/` path has a canonical replacement under
  `.config/tooling/control_plane/team/`;
- the retained IDE and lint README variants reintroduce noncanonical script or just command
  guidance that current directives reject.

---

## Goals / Non-Goals

**Goals:**

- Close narrow absorbed or stale config entries through tracked design-prep decisions.
- Preserve current command-plane and control-plane/team authority.
- Leave larger policy TOML deltas queued for direct review.

**Non-Goals:**

- Copy retained files from the design-prep worktree.
- Resolve the whole config-policy bucket.
- Change role-matrix, IDE, or lint runtime behavior.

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

  - Do not add a config-specific quarry ledger. Exact-path decisions are enough for this bounded
    slice.

---

## Decisions

- Use exact-path decisions rather than a `.config/` prefix so broad policy surfaces remain open.
- Use `absorbed` for retired `agents/team` paths because current `dev` has the canonical
  `control_plane/team` surface.
- Use `rejected` for IDE and lint READMEs because absorbing them would regress command guidance to
  retired script surfaces.

---

## Risks / Trade-offs

- Risk: the retained role matrix contains minor wording not present in the canonical template.
  Mitigation: the current canonical template already owns the role-matrix truth and current MCP/skill
  routing; future wording changes should target that path directly.
- Risk: closing README variants hides historical command examples.
  Mitigation: the retained design-prep worktree remains available as historical evidence, while
  active command guidance stays canonical.

---

## Migration Plan

- Add exact tracked resolution decisions for the five paths.
- Update the terminal absorption note.
- Validate OpenSpec and design-prep reports.
- Archive the change through the official workflow.

---

## Open Questions

- None.

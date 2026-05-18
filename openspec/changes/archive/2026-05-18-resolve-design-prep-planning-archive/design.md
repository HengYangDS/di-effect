# Design: resolve-design-prep-planning-archive

---

## Context

`di-effect repo task-branch design-prep-triage` groups the remaining retained quarry entries into
semantic buckets. The low-risk planning archive subset contains 18 `queued_design_fact` paths under
`docs/planning/archive/` and `docs/planning/ecosystem/archive/`.

Current `docs/planning/README.md` treats archived planning material as historical context and
resolves conflicts in favor of the active operations blueprint set. The retained quarry versions
therefore should not be direct absorption sources, even when they contain useful migration-era
context.

---

## Goals / Non-Goals

**Goals:**

- Close the planning archive subset through auditable tracked resolution decisions.
- Keep archive files available as historical evidence rather than implementation input.
- Leave non-archive planning, package, rule, skill, and test entries queued for focused review.

**Non-Goals:**

- Merge or copy retained design-prep planning archive files.
- Reclassify active planning docs or operations blueprints.
- Change design-prep tooling behavior.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Active change folder under `openspec/changes/`.
  - Capability delta for `control-plane-coordination`.
  - Official archive workflow for lifecycle closeout.

- Repo-local extensions retained:

  - `.config/tooling/repo/design_prep_resolutions.toml` as the tracked resolution policy.
  - `di-effect repo task-branch design-prep-terminal` as read-only terminal accounting.
  - `di-effect repo task-branch design-prep-triage` as read-only semantic queue projection.

- Rejected parallel workflow:

  - Do not add a planning-archive-specific command or second ledger. The existing resolution ledger
    already models evidence, decisions, and path-prefix selectors.

---

## Decisions

- Use two `path_prefix` selectors for `docs/planning/archive/` and
  `docs/planning/ecosystem/archive/` so the decision matches the semantic archive boundary.
- Mark the selectors `rejected`, not `absorbed`, because current `dev` does not need these quarry
  copies to become active truth.
- Route the capability delta to `control-plane-coordination` because design-prep terminal accounting
  and retained quarry handling already live there.

---

## Risks / Trade-offs

- Risk: a future useful implementation idea inside an archived planning packet could be hidden by
  closing the path. Mitigation: the decision rejects direct absorption only; the retained quarry and
  current archive docs remain available as historical evidence.
- Risk: broad prefix selectors could close too much. Mitigation: terminal accounting as of
  2026-05-18 shows exactly 18 queued entries under these prefixes, all under explicit archive paths.

---

## Migration Plan

- Add the two tracked resolution decisions.
- Update terminal absorption documentation with the planning archive pack outcome.
- Validate OpenSpec and design-prep resolution, terminal, and triage reports.
- Archive the change through the official workflow.

---

## Open Questions

- None.

# Design: Harden Module Subpackage Governance

______________________________________________________________________

## Context

The repository already hardened package roots through `check_package_init_boundaries`: package
`__init__.py` files must stay declaration-only, keep `__all__ = []`, and avoid same-package
re-exports. That policy is incompatible with the older guideline branch that still permits one
concept to remain spread across sibling prefix files plus a facade story.

The result is structural drift instead of clarity. `repo_ontology*`, `section_governance*`,
`skill_discovery*`, `openspec_changed*`, `openspec_spec*`, `openspec_change*`,
`governance_kernel*`, `tool_stack*`, `branch_promotion*`, `_hook*`, `_pre_commit*`,
`_pre_push*`, and similar families are evidence that concept ownership is leaking into file names
because the namespace model was never made singular.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Make namespace ownership the only governed split model for multi-file library concepts.
- Keep package-root boundaries uniform: boundary-only `__init__.py`, explicit concrete imports,
  optional `api.py` when a stable facade is needed.
- Harden targeted proof lanes so touched families cannot continue in prefix-family form one file at
  a time.
- Remove the conflicting same-package guidance branch instead of layering more exceptions onto it.

**Non-Goals:**

- Migrate every existing historical family in this change.
- Enforce namespace-family findings across tests or generic script naming.
- Preserve old import paths through compatibility re-export shims.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec/changes/<slug>/` proposal, design, tasks, and delta-spec lifecycle
  - `openspec/specs/<capability>/spec.md` as the single live owner for architecture and proof
    behavior

- Repo-local extensions retained:

  - `check_module_layout` as the proof-lane enforcement surface
  - `check_package_init_boundaries` as the boundary-only package-root enforcement surface
  - [rules/guidelines/context_rationale.md](../../../../rules/guidelines/context_rationale.md)
    as the human-facing repository rationale surface

- Rejected parallel workflow:

  - Keep-vs-split branching between same-package prefix families and owned subpackages. It was
    rejected because package-root boundaries are already singular, so a second split dialect only
    creates conflict, longer filenames, and weaker enforcement.

______________________________________________________________________

## Decisions

- Decision: one concept owns one namespace.
  Rationale: a single-file concept maps to `<concept>.py`; a multi-file concept maps to
  `<concept>/`. This is the smallest rule that covers file naming, import shape, package roots, and
  test mirroring without extra exception branches.
- Decision: package roots stay boundary-only.
  Rationale: `__init__.py` becomes a namespace marker instead of an alternate API layer. Public
  imports come from `api.py` when one stable facade is needed, or from concrete submodules when no
  facade is justified.
- Decision: namespace-family enforcement is a targeted ratchet for governed library code.
  Rationale: existing historical debt is large enough that immediate repo-wide full-scan failure
  would force baseline churn or a large unrelated migration wave. Targeted enforcement keeps the
  rule hard for touched families without introducing new waiver shells.
- Decision: the change ships multiple reference migrations, not one-off exceptions.
  Rationale: `repo_ontology/`, `section_governance/`, `quality_tool_inventory/`,
  `skill_discovery/`, `openspec_changed/`, `openspec_spec/`, `openspec_change/`, and
  `governance_kernel/`, `tool_stack/`, `branch_promotion/`, `.githooks/_hook/`,
  `.githooks/_pre_commit/`, and `.githooks/_pre_push/` now demonstrate the same end state across
  loader, policy, reporting, aggregate, and runtime-gating concepts. The rule is therefore shown
  as a reusable structural invariant rather than a special-case fix for one family.

______________________________________________________________________

## Risks / Trade-offs

- Risk: targeted-only enforcement leaves untouched historical families in place for now.
  Mitigation: the rule is singular and hard for any touched family, and the repository can migrate
  the remaining families incrementally without inventing new exception files.
- Risk: the current detection uses stable static evidence (`library` context plus family-size
  threshold) rather than trying to infer every possible conceptual split.
  Mitigation: that keeps false positives low while still catching the large structural families that
  motivated the change.
- Risk: import paths for migrated concepts change.
  Mitigation: this change updates the tracked call sites directly and intentionally avoids
  compatibility re-export shims so the repository converges to one import model.

______________________________________________________________________

## Migration Plan

- Migrate active families from `<concept>*.py` files to `<concept>/` subpackages when touched.
- Keep `__init__.py` boundary-only and place any stable facade in `api.py`.
- Update call sites and mirrored tests in the same change.
- Let `check_module_layout` expand touched families so partial edits fail until the whole family is
  migrated.
- Burn down the remaining historical families in follow-up changes instead of introducing waivers.

______________________________________________________________________

## Open Questions

- Whether the namespace-family detector should later widen beyond `library` context once the current
  production-family debt is reduced.
- Whether the stable-evidence threshold should drop below four sibling files after the largest
  historical families are retired.

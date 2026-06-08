# Proposal: Broad Term Semantic Tightening

---

## Why

The repository already blocks some broad or unstable names, but active docs can still carry labels
such as `final`, `support`, `helper`, `common`, `utils`, `manager`, `service`, `reference`, or
`source` when those words do not identify the actual owner, role, or lifecycle state.

That weakens navigation and makes future agents preserve vague names instead of asking what the
surface actually owns.

## What Changes

In scope:

- Repair active broad or unstable naming that current governance already detects.
- Scan active docs/code for broad terminology and tighten high-confidence cases to owner-specific
  wording.
- Rename closure-workflow surfaces that used a relative validation phase label for a governed
  tracked-artifact closeout state.
- Rename package-topology convergence record keys that used broad owner labels for authority
  surfaces.
- Preserve legitimately domain-specific terms where the surrounding name already supplies the
  subject.

Out of scope:

- Large cross-package code moves.
- Compatibility aliases for renamed docs.
- Archive rewrites beyond active navigation or generated metadata needed by the rename.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `taxonomy-governance`: subject=broad-term-semantic-tightening; reuse=extend; change=active names
  and navigation labels must avoid broad or unstable tokens unless the surrounding phrase names the
  exact owner, lifecycle state, or domain subject; facet:lifecycle=validation;
  facet:surface=docs,schema; facet:authority=repo-local
- `change-lifecycle`: subject=closure-validation-closeout-naming; reuse=extend; change=tracked
  artifact drift discovered by closure validation is named by the closure state rather than a
  relative phase label; facet:lifecycle=validation; facet:surface=docs,schema;
  facet:authority=repo-local

## Impact

- Active docs and DocOS metadata affected by semantic naming governance.
- OpenSpec taxonomy requirement for broad term narrowing.
- OpenSpec change-lifecycle requirement naming for closure validation drift.
- Focused docs and naming validations.

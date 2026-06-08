# Proposal: Semantic Accuracy Closeout Governance

---

## Why

The semantic accuracy batch has already narrowed SSOT usage, ordinal Markdown reference keys, and
generic role labels across several bounded phases. The closeout phase needs a repo-wide validation
contract so remaining semantic cleanup continues to reuse existing governance gates instead of
creating phase-specific aliases, compatibility wrappers, or ad hoc review labels.

SSOT remains the single source of truth principle. The problem is not the principle; it is using
`SSOT-*`, `ref-N`, or similarly broad labels as generic identifiers where a concrete domain meaning
is required.

---

## What Changes

In scope:

- Add a repo-ontology requirement for semantic accuracy closeout through existing naming,
  identifier, retired-term, reference-label, OpenSpec, and DocOS gates.
- Run full-repository semantic validation instead of only changed-path validation.
- Resolve any high-confidence residual semantic findings in place without adding aliases, forwarding
  shells, or compatibility exceptions.

Out of scope:

- Rewriting archived historical records by default.
- Renaming SSOT where it correctly means single source of truth.
- Introducing a new semantic naming checker or second reference-label policy.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repo-ontology-governance`: subject=semantic-accuracy-closeout; reuse=extend; change=repo-wide
  semantic accuracy closeout must reuse canonical governance gates and narrow generic labels without
  preserving aliases; facet:lifecycle=validation; facet:surface=docs,schema;
  facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `openspec/specs/repo-ontology-governance/spec.md`
  - `di-effect repo check governance semantic-naming`
  - `di-effect repo check governance identifier-review`
  - `di-effect docs check content reference-labels`

- Interfaces, migrations, or operational risks:

  - No public runtime interface changes.
  - Archive and negative proof fixtures remain historical evidence unless explicitly included in a
    targeted cleanup.

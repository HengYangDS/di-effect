# control-plane-coordination Delta

## ADDED Requirements

### Requirement: Design-Prep Resolution Ledger Supports Scoped Selectors

The design-prep terminal accounting layer MUST support auditable resolution decisions for exact
paths and relative path prefixes, while keeping the retained design-prep worktree read-only.

#### Scenario: exact path resolution overrides a broader prefix resolution

- GIVEN a tracked design-prep resolution for `path_prefix = "scripts/"`
- AND a tracked design-prep resolution for `path = "scripts/checks/check_doc.py"`
- WHEN terminal accounting evaluates `scripts/checks/check_doc.py`
- THEN it MUST apply the exact-path resolution
- AND it MUST NOT apply the broader prefix resolution to that path

#### Scenario: prefix resolution applies to matching terminal entries

- GIVEN a tracked design-prep resolution for `path_prefix = "scripts/"`
- AND the retained design-prep terminal ledger contains multiple paths under `scripts/`
- WHEN terminal accounting builds dispositions
- THEN every matching `scripts/` path MUST receive the prefix resolution disposition
- AND the resolution report MUST expose the number of matched terminal paths

#### Scenario: invalid or duplicate scoped selectors are rejected

- GIVEN a tracked design-prep resolution row has neither `path` nor `path_prefix`
- OR it declares both `path` and `path_prefix`
- OR another row declares the same selector kind and selector value
- WHEN the resolution ledger is built
- THEN the row MUST report an error
- AND the invalid or duplicate row MUST NOT apply to terminal dispositions

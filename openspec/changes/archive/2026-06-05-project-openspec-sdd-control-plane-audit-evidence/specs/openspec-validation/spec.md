# Delta for openspec-validation

---

## MODIFIED Requirements

### Requirement: SDD Control Plane Audit Evidence Is Read Only

Repository OpenSpec validation evidence MUST support SDD control-plane audits by preserving
boundary-class diagnostics as review evidence and by leaving SSOT mutation to explicit OpenSpec
changes.

#### Scenario: audit evidence enumerates boundary coverage

- GIVEN maintainers audit OpenSpec SDD control-plane coverage
- WHEN validation evidence is gathered
- THEN the evidence MUST identify the relevant SSOT surfaces, derived projections, validation gates,
  and residual review signals
- AND each item MUST retain enough path or command identity for maintainers to trace it back to the
  owning surface

#### Scenario: audit evidence does not mutate control-plane surfaces

- GIVEN validation evidence reports missing coverage, stale projections, archived diagnostics, or
  workspace residue
- WHEN the audit completes
- THEN the evidence MUST remain read-only
- AND any mutation to live specs, capability profiles, dynamic facet policy, active changes, archive
  history, or generated projections MUST occur through a separate explicit OpenSpec change

#### Scenario: audit evidence distinguishes gaps from owner decisions

- GIVEN an audit identifies an uncovered facet, duplicated subject, missing gate, stale projection,
  or residual archive diagnostic
- WHEN maintainers review the finding
- THEN the finding MUST be classified as a gap or residual signal
- AND it MUST NOT imply a capability split, owner merge, facet registry mutation, or archive rewrite
  until maintainers accept that remediation through the normal change lifecycle

#### Scenario: audit command emits traceable read-only artifacts

- GIVEN an operator runs `di-effect repo openspec control-plane-audit`
- WHEN the command completes
- THEN it MUST write JSON and Markdown artifacts under the canonical OpenSpec artifact root
- AND the JSON payload MUST group rows by boundary class
- AND each row MUST include either a repo-relative path or a public command identity
- AND every row MUST mark direct mutation as disallowed from the audit surface

#### Scenario: audit command stays in help and type proof surfaces

- GIVEN `di-effect repo openspec control-plane-audit` is published as a repository CLI command
- WHEN maintainers run the CLI help contract and tooling type proof
- THEN the tracked help contract lock MUST include the audit command
- AND the audit payload summary MUST expose boundary-class counts without untyped nested indexing
- AND `di-effect repo check quality ty packages/di-effect-tooling` MUST pass for the audit report
  builder

#### Scenario: audit command remains a projection rather than a gate

- GIVEN audit rows include missing coverage classes, stale projection classes, archived diagnostics,
  or workspace residue classes
- WHEN the command renders its report
- THEN it MUST classify those rows as review evidence
- AND it MUST NOT fail solely because review evidence exists
- AND existing validation commands MUST remain the enforcement surfaces for their own checks

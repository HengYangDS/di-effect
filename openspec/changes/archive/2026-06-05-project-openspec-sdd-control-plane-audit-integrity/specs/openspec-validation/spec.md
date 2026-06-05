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
- AND any mutation to live specs, capability profiles, dynamic facet policy, active changes,
  archive history, or generated projections MUST occur through a separate explicit OpenSpec change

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

#### Scenario: audit payload classifies row coverage status

- GIVEN an operator runs `di-effect repo openspec control-plane-audit`
- WHEN the command builds its JSON payload
- THEN each row MUST include a coverage status that distinguishes covered rows, gap rows, and review
  evidence rows
- AND each boundary-class summary MUST count its rows by coverage status
- AND the top-level summary MUST count covered, gap, and review rows across the whole payload

#### Scenario: audit status does not create a blocking gate

- GIVEN the audit payload contains one or more gap or review rows
- WHEN the control-plane audit command completes
- THEN the command MUST still complete as a read-only report
- AND mutation or enforcement MUST remain owned by explicit OpenSpec changes and existing
  validation gates rather than by the audit status projection

#### Scenario: audit payload publishes integrity checks

- GIVEN an operator runs `di-effect repo openspec control-plane-audit`
- WHEN the command builds its JSON payload
- THEN the payload MUST include an integrity object
- AND the integrity object MUST check row id uniqueness, known boundary classes, trace identity,
  known coverage status, and explicit audit mutation policy
- AND the top-level summary MUST publish integrity status and integrity issue count

#### Scenario: audit integrity remains read-only review evidence

- GIVEN the audit integrity object reports duplicate row ids, unknown boundary classes, missing
  trace identity, missing coverage status, or missing mutation policy
- WHEN the command completes
- THEN it MUST report those integrity issues as review evidence
- AND it MUST NOT mutate the audit inventory, OpenSpec truth surfaces, generated projections, or
  validation gate definitions directly

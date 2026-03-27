# Document Lifecycle Specification

---

## Purpose

Lifecycle, freshness, status, naming scope, and authored-content integrity for governed documents.

---

## Requirements

### Requirement: Document Lifecycle

Every document under `docs/` MUST have a `Status` field and a `Last Updated` date.

#### Scenario: Stale document detection

- GIVEN a document whose `Last Updated` exceeds its `review_after` threshold
- WHEN the freshness check runs
- THEN the document is flagged as stale
- AND an issue is created for review

### Requirement: ADR Traceability

Architecture Decision Records MUST reside in `docs/adr/` with a sequential
numeric prefix and a descriptive slug.

#### Scenario: New decision record

- GIVEN an architectural decision that affects cross-cutting concerns
- WHEN the decision is documented
- THEN a file `DEC-NNNN-<slug>.md` is created in `docs/adr/`
- AND the decision references impacted specs and changes

### Requirement: Documentation Naming Gate Scope

The `run_policy` document naming step MUST enforce naming rules only within the governed docs root configured for repository governance.

#### Scenario: Policy naming step runs against governed docs root

- GIVEN a policy execution that includes `check_doc_naming.py`
- WHEN `run_policy.py` builds the command arguments
- THEN it MUST pass `--root docs`
- AND the naming check MUST evaluate only the governed docs surface

#### Scenario: Legacy docs outside the governed docs root do not block the naming lane

- GIVEN legacy documentation outside the governed docs root
- WHEN the SSOT naming gate runs through `run_policy.py`
- THEN those files MUST remain outside the enforced scope
- AND the naming rule itself stays unchanged

### Requirement: CLI Inventory Sync Preserves Authored Content

Generated CLI inventory synchronization MUST update only the designated generated block in the runbook surface.

#### Scenario: CLI inventory sync refreshes generated output

- GIVEN a runbook document with an explicit generated inventory block
- WHEN the CLI inventory sync command runs
- THEN it MUST rewrite only the generated block contents
- AND authored content outside that boundary MUST remain unchanged

### Requirement: DocOS And RepoOS Stay Separate

The repository MUST keep `docs/_meta/` as the documentation-domain control plane and MUST place repo-wide ontology and control inputs under `.config/tooling/repo/meta/` so documentation governance does not become the whole-repo meta plane.

#### Scenario: Docs governance stays local to the docs domain

- GIVEN a governed document under `docs/`
- WHEN DocOS classifies, validates, or catalogs that document
- THEN `docs/_meta/` MUST remain the authoritative docs-domain control plane
- AND non-document repo assets MUST NOT be forced into `docs/_meta/` as their canonical metadata source

#### Scenario: Repo-wide ontology governs non-doc surfaces

- GIVEN a package, proof surface, tool shell, or resource pack outside `docs/`
- WHEN automation needs canonical repo-wide ontology metadata
- THEN it MUST resolve that metadata from `.config/tooling/repo/meta/` or its compiled views
- AND DocOS MAY consume that metadata only as a downstream projection where needed

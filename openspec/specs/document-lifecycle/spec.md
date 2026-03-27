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

### Requirement: Doc Size Exceptions Retire When Documents Are Restructured

The documentation size exception inputs MUST retire stale exemptions once a governed document is
restructured so the original path no longer requires the exception.

#### Scenario: docs-root path exemption becomes stale after a split

- GIVEN `.size_exemptions.txt` lists a governed document path under `docs/`
- AND the document is split into companion docs so the original path falls below the hard size
  threshold
- WHEN the documentation size policy inputs are refreshed
- THEN the stale path exemption MUST be removed
- AND the extracted content MUST remain under canonical `docs/` paths

#### Scenario: filename-based size exemption no longer resolves

- GIVEN the doc size policy lists legacy exempt filenames
- AND some of those filenames no longer resolve to any governed document
- WHEN the tracked policy inputs are updated
- THEN the non-resolving filename exemptions MUST be removed
- AND only filenames that still map to live governed docs MAY remain exempt

### Requirement: Naming Exceptions Track Live Convention Files Only

Documentation naming exception lists MUST only retain convention filenames that still exist on the
governed docs surface, and repo-wide Markdown casing checks MUST resolve their uppercase convention
allowlists from the same tracked naming policy.

#### Scenario: governed docs convention inventory stays aligned to live files

- GIVEN the doc naming policy lists governed-doc convention filenames such as `README.md` or
  `CHANGELOG.md`
- WHEN the doc naming check refreshes its governed inventory under the tracked docs root
- THEN any configured convention filename missing from that live governed surface MUST be reported
- AND only live convention filenames MAY remain exempt in the governed docs lane

#### Scenario: repo-wide markdown casing honors shared policy allowlists

- GIVEN the repository checks Markdown filename casing outside the governed docs root
- WHEN the casing lane evaluates uppercase convention files or repo-root exception files
- THEN it MUST read those allowlists from the tracked doc naming policy
- AND script-local hard-coded exception inventories MUST not be the source of truth

#### Scenario: generated DocOS health reporting uses semantic kebab-case output

- GIVEN DocOS generates its tracked health report under `docs/_meta/`
- WHEN the health-report artifact path is resolved
- THEN the generated filename MUST follow semantic kebab-case naming as `health-report.md`
- AND the legacy underscore path MUST not remain the default output target

### Requirement: Governed Names Must Encode Stable Object Identity

Governed Markdown filenames and active OpenSpec change folder slugs MUST describe the stable
subject they identify instead of editorial posture, temporary state, or promissory quality claims.

#### Scenario: governed Markdown filename uses unstable status wording

- GIVEN a governed Markdown file under the tracked semantic naming roots
- WHEN its filename introduces unstable status tokens such as `current`, `latest`, or `final`
- THEN the semantic naming gate MUST fail that path
- AND the required lifecycle signal MUST move to metadata, registry state, redirects, or governed
  lifecycle containers instead of the filename

#### Scenario: active change slug uses rhetorical or phase-shell wording

- GIVEN an active change under `openspec/changes/`
- WHEN the change folder name uses rhetorical or phase-shell shells such as `full-picture`,
  `perfect-design`, `planning02`, or `p5-p6`
- THEN the semantic naming gate MUST reject the slug
- AND the change name MUST be rewritten to the stable problem or contract it changes

### Requirement: Series Prefix Families Require Registration And Scoped Meaning

Series-prefix filenames MUST use a tracked registry that defines the meaning and allowed roots for
each family.

#### Scenario: unregistered series prefix appears in governed Markdown

- GIVEN a governed Markdown filename matches the tracked series-prefix shape
- WHEN its prefix is not registered in the semantic naming policy
- THEN the semantic naming gate MUST fail the file
- AND no new series family MAY become a repo convention without SSOT approval and policy
  registration

#### Scenario: registered prefix appears outside its canonical roots

- GIVEN a series prefix is registered with one or more canonical roots
- WHEN a governed Markdown file reuses that prefix outside those roots
- THEN the semantic naming gate MUST fail the file
- AND the prefix MAY remain valid only inside its declared roots

### Requirement: Historical Naming Debt Must Be Explicit And Non-Precedential

Historical naming debt that cannot yet be renamed MUST be tracked as an explicit exception with an
exact path and rationale, and those exceptions MUST not widen the default naming rule. When such
debt is retired, the rename MUST preserve current-truth identity and compatibility in the same
change.

#### Scenario: frozen historical filename remains in place

- GIVEN a historical file keeps a non-faithful filename for compatibility or audit preservation
- WHEN the repository keeps that path live
- THEN the exact path, allowed tokens or patterns, and reason MUST be registered in
  machine-readable policy
- AND the exception MUST remain limited to that path rather than acting as a general allowlist

#### Scenario: new file tries to reuse a historical exception pattern

- GIVEN the semantic naming policy already records a historical exception
- WHEN a new path introduces the same unstable token or rhetorical shell without its own approved
  exception entry
- THEN the semantic naming gate MUST fail the new path
- AND compatibility MUST be handled through redirects or stable-path contracts instead of copied
  debt

#### Scenario: retiring a live exception-backed document rename

- GIVEN a live governed document is renamed to retire a historical naming exception
- WHEN the rename wave updates repository current truth
- THEN the document registry MUST preserve the existing Doc ID while updating the canonical path and
  title
- AND a compatibility redirect from the retired path to the new canonical path MUST be published
  for the tracked compatibility window

#### Scenario: retiring an exception closes references and the waiver itself

- GIVEN a historical naming exception path has been renamed to a semantically faithful canonical
  path
- WHEN maintainers regenerate DocOS views and refresh active references
- THEN active docs, scripts, and tests MUST resolve to the new canonical path
- AND the retired exception entry MUST be removed from the machine-readable naming policy in that
  same change

#### Scenario: all live naming debt is retired from the governed surface

- GIVEN every previously exception-backed live governed document has been renamed to a semantically
  faithful canonical path
- WHEN maintainers update registry state, redirects, and active references in the same retirement
  wave
- THEN the semantic naming exception inventory MAY become empty
- AND no dormant waiver rows may remain in machine-readable policy once the live debt is gone

### Requirement: DocOS Registry Sync Uses Canonical Filesystem Source

The `scripts.docs.generate_ssot_views` command MUST treat the filesystem as the default current
truth source for SSOT registry synchronization.

#### Scenario: registry sync runs without an explicit source flag

- GIVEN governed SSOT documents live on the repository filesystem
- WHEN `scripts.docs.generate_ssot_views` runs without `--source`
- THEN it MUST default to `filesystem`
- AND the derived registry artifacts MUST be rebuilt from the current filesystem state

#### Scenario: legacy registry-md mode remains explicit only

- GIVEN a maintainer needs compatibility behavior for older workflows
- WHEN `scripts.docs.generate_ssot_views` is invoked with `--source registry-md`
- THEN the command MAY use registry markdown as an explicit compatibility input
- AND that mode MUST not remain the default current-truth source

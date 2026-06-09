# Document Lifecycle Specification

---

## Purpose

Lifecycle, freshness, status, naming scope, and authored-content integrity for governed documents.

---
## Requirements
### Requirement: Document Lifecycle

Every document under [`docs/`](../../../docs/README.md) MUST publish `Status`, `Reference map`, and
freshness metadata. Ordinary governed docs MUST use `Last Updated`; ADR records MAY satisfy the
freshness field with `Last Updated`, `Date`, or `Updated`.

#### Scenario: governed SSOT docs require reference map metadata

- GIVEN a governed SSOT document under [`docs/`](../../../docs/README.md)
- WHEN `packages/di-effect-tooling/src/di_effect_tooling/docs/quality/ssot_metadata.py` validates
  the file
- THEN the document MUST expose `Status` and `Reference map` metadata after the H1
- AND non-ADR docs MUST expose `Last Updated`

#### Scenario: governed SSOT metadata uses one parser-stable block

- GIVEN a governed SSOT document under [`docs/`](../../../docs/README.md)
- WHEN `packages/di-effect-tooling/src/di_effect_tooling/docs/quality/ssot_metadata.py` validates
  the file
- THEN the first non-blank lines after the H1 MUST form one contiguous metadata block
- AND each metadata entry MUST use a top-level single-line `- **Key**:` bullet
- AND the metadata block MUST end before body paragraphs, tables, code fences, or ordinary body
  bullet lists

#### Scenario: ADR metadata accepts tracked freshness aliases

- GIVEN an ADR record under `docs/decisions/adr/accepted/` or `docs/decisions/adr/archive/`
- WHEN the SSOT metadata proof validates the file
- THEN `Last Updated`, `Date`, or `Updated` MAY satisfy the freshness requirement
- AND `Reference map` MUST still remain required

### Requirement: Root Guidance Contracts Use Current Registry Semantics

Repository root guidance documents MUST satisfy their declared document contracts, and registry
completeness checks MUST inspect the current registry entry key without reviving retired key shapes.

#### Scenario: examples README satisfies declared heading contract

- GIVEN `docs/_meta/contracts.toml` declares the `examples-root-readme-structure` contract
- WHEN the root guidance document contract test evaluates `examples/README.md`
- THEN `examples/README.md` MUST expose the required `Directory Contract`, `Run`, `Subject Map`,
  `Core`, `Pipeline DSL`, `Data Platform`, and `More Navigation` headings in declared order
- AND the document MUST continue to explain authored example boundaries without becoming a generated
  artifact index

#### Scenario: registry completeness ignores retired entries key

- GIVEN registry completeness checks read current DocOS registry entries from the `documents` key
- AND a payload contains only the retired `entries` key
- WHEN `check_registry_completeness` evaluates that payload
- THEN the checker MUST NOT treat `entries` as the current registry authority
- AND missing-field diagnostics MUST apply to malformed current `documents` entries

### Requirement: ADR Traceability

Architecture Decision Records MUST reside in
[`docs/decisions/adr/`](../../../docs/decisions/adr/README.md) with a sequential numeric prefix and
a descriptive slug.

#### Scenario: New decision record

- GIVEN an architectural decision that affects cross-cutting concerns
- WHEN the decision is documented
- THEN a file `adr-NNN-<slug>.md` is created under
  [`docs/decisions/adr/accepted/`](../../../docs/decisions/adr/accepted)
- AND the decision references impacted specs and changes

### Requirement: Active Docs Reference Live OpenSpec Capability Specs

Active governed docs MUST reference OpenSpec authority through live capability-local
`openspec/specs/<capability>/spec.md` surfaces in metadata and prose, and metadata references MUST
use canonical `links` list entries or `links.specs` collections rather than retired singular
`links.spec` keys.

#### Scenario: active docs reject retired singular OpenSpec metadata keys

- GIVEN an active governed document declares `links.spec` in frontmatter
- WHEN `di-effect docs check governance active-doc-links` scans the document
- THEN the check MUST fail with the concrete path and line
- AND maintainers MUST express the OpenSpec reference as a `links` list entry or `links.specs`
  collection item

### Requirement: Documentation Naming Gate Scope

The `run_policy` document naming step MUST enforce naming rules only within the governed docs root
configured for repository governance.

#### Scenario: Policy naming step runs against governed docs root

- GIVEN a policy execution that includes
  \[`packages/di-effect-tooling/src/di_effect_tooling/docs/governance/naming.py`\][implementation-doc-naming]
- WHEN [`run.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/cli/run.py)
  builds the command arguments
- THEN it MUST pass `--root docs`
- AND the naming check MUST evaluate only the governed docs surface

#### Scenario: Historical docs outside the governed docs root do not block the naming lane

- GIVEN historical documentation outside the governed docs root
- WHEN the SSOT naming gate runs through \[`run.py`\][implementation-policy-run]
- THEN those files MUST remain outside the enforced scope
- AND the naming rule itself stays unchanged

### Requirement: CLI Inventory Sync Preserves Authored Content

Generated CLI inventory synchronization MUST update only the designated generated block in the
runbook surface, governed Markdown surfaces MUST avoid dead Markdown links for non-tracked local or
runtime paths while preserving semantic visible link labels, configured authority-target labels, and
semantic reference keys across live records, and proof helpers MUST read curated inventory table
fixtures without requiring generated block markers.

#### Scenario: governed docs render non-tracked local and runtime paths as literals

- GIVEN a governed document mentions a local-only `.ai/...` path or a runtime artifact path under
  `var/`
- AND the repository does not track a live target at that location
- WHEN maintainers normalize the document
- THEN the path MUST be rendered as a literal code reference instead of a Markdown link
- AND tracked repository targets MAY remain Markdown links

#### Scenario: semantic link labels identify reference roles

- GIVEN a tracked Markdown document uses a reference-style or inline Markdown link to point at a
  code module, proof, decision, registry, schema, runbook, evidence artifact, workflow surface,
  external target, resource, or supporting document
- WHEN documentation content checks scan that document
- THEN the visible link label MUST identify the target role or concrete target identity
- AND generic labels such as `source` or `reference` MUST NOT be accepted as the visible link label
- AND documentation normalizers MUST NOT generate new `source` or `reference` link labels when
  rewriting long links
- AND when no semantic role applies, documentation normalizers MUST use concrete target identity
  rather than a generic fallback label

#### Scenario: semantic reference label checks skip archived records

- GIVEN a tracked Markdown document lives under an `archive` path segment
- WHEN documentation content checks scan semantic reference labels
- THEN the checker MUST skip that archived document
- AND historical `source` link labels in archived records MUST NOT require rewrite
- AND live documentation surfaces outside archive paths MUST remain governed by semantic link-label
  validation

#### Scenario: default semantic reference label scan covers live governed Markdown

- GIVEN a live governed Markdown document exists under docs, rules, skills, OpenSpec specs, an
  active OpenSpec change, or a root agent entrypoint
- AND that live document uses a generic visible link label such as `source` or `reference`
- WHEN `di-effect docs check content reference-labels` runs without explicit path arguments
- THEN the checker MUST report the generic link label
- AND the default scan MUST use the existing repo Markdown path scanner and fingerprint cache rather
  than adding a second OpenSpec-specific checker

#### Scenario: semantic reference label policy is machine-owned

- GIVEN the repository validates semantic Markdown reference labels
- WHEN `di-effect docs check content reference-labels` evaluates live governed Markdown
- THEN the checker MUST load disallowed generic labels, canonical target label scope, and canonical
  target label rows from the tracked native Markdown policy
- AND diagnostics SHOULD derive suggested semantic role labels from that same policy
- AND cache fingerprints MUST include the policy file so policy-only changes rerun the check
- AND the checker MUST NOT introduce a separate reference-label policy file or second rules engine

#### Scenario: agent guide contract reuses semantic link-label policy

- GIVEN a live rules or agent entrypoint document loaded by `di-effect control-plane check guide`
- AND the document uses a visible Markdown link label that the native Markdown policy classifies as
  generic, such as `source` or `reference`
- WHEN the agent guide contract check evaluates the document
- THEN it MUST report the generic link label as a rule-interface issue
- AND it MUST derive the disallowed labels from `.config/tooling/repo/doc_native_markdown.toml`
- AND it MUST reuse the existing semantic reference-label validation runtime rather than adding a
  second rules-specific parser

#### Scenario: active repository surfaces use semantic reference keys

- GIVEN a live Markdown document is an active repository entrypoint, top-level subsystem README,
  live OpenSpec spec, active OpenSpec change document, or tracked skill Markdown file
- AND that document uses reference-style Markdown links or definitions
- WHEN `di-effect docs check content reference-labels` evaluates the document
- THEN generic ordinal keys such as `[ref-1]` MUST be reported before merge
- AND every accepted reference key MUST use the native Markdown policy prefix taxonomy as
  `<prefix>-<meaning>`
- AND the scope, disallowed key patterns, allowed prefixes, and archive exclusions MUST come from
  `.config/tooling/repo/doc_native_markdown.toml`
- AND archived OpenSpec changes or archived historical documents MUST remain excluded from this
  active-surface rule

#### Scenario: package and tool READMEs use semantic reference keys

- GIVEN a live package README under `packages/*/README.md` or a live tool README under
  `tools/**/*.md`
- AND the file uses reference-style Markdown links or definitions
- WHEN `di-effect docs check content reference-labels` evaluates the document
- THEN generic ordinal keys such as `[ref-1]` MUST be reported before merge
- AND accepted keys MUST use the native Markdown policy prefix taxonomy as `<prefix>-<meaning>`
- AND visible link labels such as `source` or `reference` MUST still be rejected when they hide the
  target role
- AND archived historical documents MUST remain outside this live README rule

#### Scenario: all live governed docs use semantic reference keys

- GIVEN a live non-archive Markdown document under docs, examples, rules, skills, system, OpenSpec
  specs, or an active OpenSpec change
- AND that document uses reference-style Markdown links or definitions
- WHEN `di-effect docs check content reference-labels` evaluates that document
- THEN generic ordinal keys such as `[ref-1]` MUST be reported before merge
- AND accepted keys MUST use the native Markdown policy prefix taxonomy as `<prefix>-<meaning>`
- AND generated decision projection code MUST emit semantic keys rather than ordinal fallback keys
- AND archived historical documents and negative proof fixtures MAY retain ordinal examples only as
  rejection or history evidence

#### Scenario: semantic reference label checks can audit archived records explicitly

- GIVEN a tracked Markdown document lives under an `archive` path segment
- AND a maintainer intentionally includes that archive path in a reference-label cleanup
- WHEN `di-effect docs check content reference-labels --include-archive <path>` runs
- THEN the checker MUST evaluate semantic visible link labels for that archived path
- AND it MUST report generic labels such as `source` or `reference`
- BUT default reference-label scans without `--include-archive` MUST continue to skip archived
  records

#### Scenario: generic provenance prefixes do not replace semantic link roles

- GIVEN a live governed Markdown document labels a linked or path-like target with a generic
  provenance prefix such as `source:` or `reference:`
- WHEN `di-effect docs check content reference-labels` evaluates that document
- THEN the checker MUST report the generic provenance label before merge
- AND the checker MUST derive the disallowed prefix labels from
  `.config/tooling/repo/doc_native_markdown.toml`
- AND ordinary prose that uses the same word without labeling a linked or path-like target MUST NOT
  be reported
- AND archived Markdown records MUST remain excluded unless explicitly included

#### Scenario: configured authority targets use canonical visible labels

- GIVEN the native Markdown policy declares canonical visible labels for a tracked authority target
- AND a live governed Markdown document inside the configured canonical-target scope links to that
  target with an inline or reference-style link
- WHEN `di-effect docs check content reference-labels` evaluates the document
- THEN the checker MUST report visible labels that are not accepted for that target
- AND the diagnostic MUST name the resolved target path and the preferred canonical label
- AND the canonical target label scope and label rows MUST come from
  `.config/tooling/repo/doc_native_markdown.toml`

#### Scenario: full runbook CLI inventory projection stays synchronized before publication

- GIVEN command catalog changes alter public CLI inventory rows
- WHEN full policy validates generated documentation projections before protected branch publication
- THEN the generated CLI inventory block in `docs/guides/reference/runbook-registry.md` MUST match
  the output of `di-effect docs inventory sync`
- AND protected branch publication MUST fail until that generated runbook projection is synchronized

#### Scenario: runbook inventory parser accepts curated markerless tables

- GIVEN a proof fixture contains a curated runbook CLI inventory table without generated block
  markers
- WHEN the runbook inventory parser loads the fixture
- THEN it MUST parse valid command, purpose, example, and source cells from the markerless table
- AND generated marker blocks MUST remain the preferred authority when both markers are present
- AND half-marked generated inventory content MUST remain fail-closed

#### Scenario: docs changed-only empty scope does not widen reference-label validation

- GIVEN policy runs in docs changed-only mode
- AND the resolved changed docs Markdown target set is empty
- WHEN the policy step catalog is assembled
- THEN semantic reference-label validation MUST be disabled with the other docs Markdown checks
- AND the policy MUST NOT invoke `di-effect docs check content reference-labels` without explicit
  targets as a fallback full docs scan

### Requirement: DocOS And RepoOS Stay Separate

The repository MUST keep [`docs/_meta/`](../../../docs/_meta) as the documentation-domain control
plane and MUST place repo-wide ontology and control inputs under
[`.config/tooling/repo/meta/`](../../../.config/tooling/repo/meta) so documentation governance does
not become the whole-repo meta plane.

#### Scenario: Docs governance stays local to the docs domain

- GIVEN a governed document under [`docs/`](../../../docs/README.md)
- WHEN DocOS classifies, validates, or catalogs that document
- THEN [`docs/_meta/`](../../../docs/_meta) MUST remain the authoritative docs-domain control plane
- AND non-document repo assets MUST NOT be forced into [`docs/_meta/`](../../../docs/_meta) as their
  canonical metadata source

#### Scenario: Repo-wide ontology governs non-doc surfaces

- GIVEN a package, proof surface, tool shell, or resource pack outside
  [`docs/`](../../../docs/README.md)
- WHEN automation needs canonical repo-wide ontology metadata
- THEN it MUST resolve that metadata from
  [`.config/tooling/repo/meta/`](../../../.config/tooling/repo/meta) or its compiled views
- AND DocOS MAY consume that metadata only as a downstream projection where needed

### Requirement: Doc Size Exceptions Retire When Documents Are Restructured

The documentation size exception inputs MUST retire stale exemptions once a governed document is
restructured so the original path no longer requires the exception.

#### Scenario: docs-root path exemption becomes stale after a split

- GIVEN `.size_exemptions.txt` lists a governed document path under
  [`docs/`](../../../docs/README.md)
- AND the document is split into companion docs so the original path falls below the hard size
  threshold
- WHEN the documentation size policy inputs are refreshed
- THEN the stale path exemption MUST be removed
- AND the extracted content MUST remain under canonical [`docs/`](../../../docs/README.md) paths

#### Scenario: filename-based size exemption no longer resolves

- GIVEN the doc size policy lists retired exempt filenames
- AND some of those filenames no longer resolve to any governed document
- WHEN the tracked policy inputs are updated
- THEN the non-resolving filename exemptions MUST be removed
- AND only filenames that still map to live governed docs MAY remain exempt

### Requirement: Naming Exceptions Track Live Convention Files Only

Documentation naming exception lists MUST only retain live convention filenames, live ordered series
directories, live exempt directories, and live repo-root allowlist entries that still resolve on the
governed docs or repository surface, and repo-wide Markdown casing checks MUST resolve those
allowlists from the same tracked naming policy.

#### Scenario: governed docs convention inventory stays aligned to live files

- GIVEN the doc naming policy lists governed-doc convention filenames such as `README.md` or
  `CHANGELOG.md`
- WHEN the doc naming check refreshes its governed inventory under the tracked docs root
- THEN any configured convention filename missing from that live governed surface MUST be reported
- AND only live convention filenames MAY remain exempt in the governed docs lane

#### Scenario: governed ordered and exempt directory inventories stay aligned to live docs

- GIVEN the doc naming policy lists ordered directory or exempt directory segments
- WHEN the doc naming check scans the governed docs surface
- THEN any configured directory segment that no longer appears in live governed doc paths MUST be
  reported
- AND the default ordered-directory inventory MUST remain empty until a reviewed numbered series
  actually exists

#### Scenario: repo-wide markdown casing honors shared policy allowlists

- GIVEN the repository checks Markdown filename casing outside the governed docs root
- WHEN the casing lane evaluates uppercase convention files or repo-root exception files
- THEN it MUST read those allowlists from the tracked doc naming policy
- AND it MUST accept conventional repo-root basenames such as `LICENSE` without forcing a Markdown
  suffix
- AND script-local hard-coded exception inventories MUST not be the source of truth

#### Scenario: repo-wide allowlist inventory stays aligned to live repo files

- GIVEN the tracked doc naming policy lists repo convention filenames or root-allowed Markdown paths
- WHEN the casing lane refreshes its live repository inventory
- THEN any configured repo filename or root-allowed path missing from the live repo surface MUST be
  reported
- AND only live repo-root allowlist entries MAY remain exempt

#### Scenario: generated DocOS health reporting uses semantic kebab-case output

- GIVEN DocOS generates its tracked health report under [`docs/_meta/`](../../../docs/_meta)
- WHEN the health-report artifact path is resolved
- THEN the generated filename MUST follow semantic kebab-case naming as `health-report.md`
- AND the retired underscore path MUST not remain the default output target

### Requirement: Format Selection Inventory Is Host-Stable

The generated format-selection JSON allowlist inventory MUST be derived from the tracked policy and
Git-tracked repository files, not from host-local runtime materialization.

#### Scenario: JSON allowlist links ignore local runtime files

- GIVEN the format-selection policy contains explicit JSON allowlist entries for local, generated,
  or runtime materialization paths
- AND those paths may exist in a developer checkout without being Git tracked
- WHEN `di-effect docs sync format-selection-guide` renders the JSON allowlist table
- THEN only Git-tracked file allowlist entries MAY render as Markdown links
- AND non-tracked file allowlist entries MUST render as code literals so link checks remain
  deterministic across task and primary worktrees
- AND the renderer MUST keep tracked-file inspection behind the repo-docs allowed execution boundary
  instead of importing lower-level Git helper modules

#### Scenario: generated docs metadata JSON appears in the format-selection inventory

- GIVEN a generated docs metadata JSON artifact is tracked under `docs/_meta`
- AND the artifact is approved as an exact JSON allowlist entry in
  `.config/tooling/repo/format_selection.toml`
- WHEN `di-effect docs sync format-selection-guide` renders the JSON allowlist table
- THEN the generator metadata MUST classify that exact file without broadening the `docs/_meta` JSON
  allowlist
- AND the generated guide table MUST include the file with a semantic generated-artifact rationale

### Requirement: Governed Repo-Path Links Track Canonical Moved Modules

Governed Markdown documents that link to tracked repository modules or package files MUST update
those links when the canonical module path moves, and stale pre-move paths MUST NOT remain in the
published document surface.

#### Scenario: package module path moves under a canonical subpackage

- GIVEN a governed Markdown document links to one tracked package module path
- AND the canonical implementation moves under a reviewed subpackage such as
  `di_effect_tooling.repo.tool_stack/`
- WHEN maintainers refresh the document after that refactor
- THEN the document link MUST point at the live canonical tracked path
- AND the stale pre-move module path MUST be removed from the document
- AND repo-path guidance checks MUST treat the stale target as a broken link

### Requirement: Governed Names Must Encode Stable Object Identity

Governed Markdown filenames and active OpenSpec change folder slugs MUST describe the stable subject
they identify instead of editorial posture, temporary state, or promissory quality claims.

#### Scenario: governed Markdown filename uses unstable status wording

- GIVEN a governed Markdown file under the tracked semantic naming roots
- WHEN its filename introduces unstable status tokens such as `current`, `latest`, or `final`
- THEN the semantic naming gate MUST fail that path
- AND the required lifecycle signal MUST move to metadata, registry state, redirects, or governed
  lifecycle containers instead of the filename

#### Scenario: active change slug uses rhetorical or phase-shell wording

- GIVEN an active change under [`openspec/changes/`](../../changes/README.md)
- WHEN the change folder name uses rhetorical or phase-shell shells such as `full-picture`,
  `perfect-design`, `planning02`, or `p5-p6`
- THEN the semantic naming gate MUST reject the slug
- AND the change name MUST be rewritten to the stable problem or contract it changes

#### Scenario: architecture planning boundary avoids roadmap identity

- GIVEN a governed architecture document only routes planning and roadmap authority to OpenSpec,
  ADR, DEC, planning, release, and package-owner surfaces
- WHEN maintainers name or link that architecture document
- THEN the document filename and displayed title MUST identify it as a planning boundary
- AND they MUST NOT preserve roadmap wording that invites delivery plans back into architecture

### Requirement: Active Decision Collection Paths Use Semantic Canonical Roots

Active ADR and DEC decision collections MUST use canonical `accepted/` directory roots rather than
temporal `current/` roots, and registry synchronization MUST preserve document identity through the
tracked redirect map when that rename happens.

#### Scenario: ADR and DEC active collections retire temporal root naming

- GIVEN the active ADR or DEC decision set previously lived under `docs/decisions/<series>/current/`
- WHEN maintainers retire that naming debt
- THEN the canonical collection root MUST become `docs/decisions/<series>/accepted/`
- AND active docs, scripts, tests, and control-plane metadata MUST refresh to the new canonical path
- AND compatibility redirects from `decisions/<series>/current/` to `decisions/<series>/accepted/`
  MUST be published

#### Scenario: registry sync preserves doc identity through redirect-backed rename

- GIVEN the DocOS registry previously tracked a document at
  `decisions/adr/current/adr-001-example.md`
- AND the redirect inventory maps `decisions/adr/current/` to `decisions/adr/accepted/`
- WHEN registry sync rebuilds from the filesystem after the canonical rename
- THEN the document at `decisions/adr/accepted/adr-001-example.md` MUST reuse the existing `doc_id`
- AND ownership, review, and status metadata MUST carry forward unless explicitly changed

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
exact path, accountable owner, rationale, review expiry, and active change binding, and those
exceptions MUST not widen the default naming rule. When such debt is retired, the rename MUST
preserve current-truth identity and compatibility in the same change.

#### Scenario: frozen historical filename remains in place

- GIVEN a historical file keeps a non-faithful filename for compatibility or audit preservation
- WHEN the repository keeps that path live
- THEN the exact path, accountable owner, reason, review expiry, active change slug, and allowed
  tokens or patterns MUST be registered in machine-readable policy
- AND the exception MUST remain limited to that path rather than acting as a general allowlist

#### Scenario: live naming exceptions stay inside the review window guardrail

- GIVEN the semantic naming policy records a historical exception for one live path
- WHEN maintainers load the policy for naming checks
- THEN the exception expiry MUST remain outside the configured review window
- AND an expired or near-expiry exception row MUST fail policy loading until maintainers renew or
  retire that debt explicitly

#### Scenario: live naming exception stays bound to an active retirement change

- GIVEN the semantic naming policy records a historical exception for one live path
- WHEN the naming gate validates that exception inventory
- THEN the row MUST declare `change_slug`
- AND `change_slug` MUST resolve under `openspec/changes/<slug>/`
- AND the gate MUST fail if the retirement change is missing or archived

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
- AND a compatibility redirect from the retired path to the new canonical path MUST be published for
  the tracked compatibility window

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

The `di-effect docs sync registry` command MUST treat the filesystem as the default current truth
source for SSOT registry synchronization.

#### Scenario: registry sync runs without an explicit source flag

- GIVEN governed SSOT documents live on the repository filesystem
- WHEN `di-effect docs sync registry` runs without `--source`
- THEN it MUST default to `filesystem`
- AND the derived registry artifacts MUST be rebuilt from the current filesystem state

#### Scenario: compatibility registry-md mode remains explicit only

- GIVEN a maintainer needs compatibility behavior for older workflows
- WHEN `di-effect docs sync registry` is invoked with `--source registry-md`
- THEN the command MAY use registry markdown as an explicit compatibility input
- AND that mode MUST not remain the default current-truth source

### Requirement: Naming Exceptions Are Renewed Before Expiry

The tracked document naming policy MUST require every exception entry to declare an owner, reason,
and expiry date, and MUST fail policy loading once an exception enters the configured review window
or expires.

#### Scenario: naming exception enters the review window

- GIVEN a tracked doc naming exception with `expires_on` inside `governance.review_window_days` of
  the current UTC date
- WHEN `di_effect_tooling.repo.doc_naming_policy` loads the policy
- THEN policy loading MUST fail with the exception identity and remaining days
- AND maintainers MUST renew or retire the entry before the naming gates can pass

#### Scenario: repo convention entry uses a conventional non-Markdown basename

- GIVEN the shared doc naming policy tracks a repo-root convention file such as `LICENSE`
- WHEN the policy loader normalizes repo convention entries
- THEN it MUST accept a single repo filename without requiring a `.md` suffix
- AND it MUST still reject path-shaped values that attempt to encode a repo-relative path

### Requirement: Companion Page Splits Retire Filename-Based Size Waivers

Governed guides MUST retire filename-based doc-size waivers once companion pages split detailed
sections into same-named section folders and the parent page keeps the stable entry anchors.

#### Scenario: hard-threshold guide is split into companion pages

- GIVEN a governed guide exceeds the hard doc-size threshold
- WHEN maintainers move detailed sections into child pages under a same-named section folder
- THEN the parent guide MUST remain the canonical entry point with stable section links
- AND the filename-based doc-size exemption MUST be removed from tracked doc-size policy

#### Scenario: companion pages remain governed documentation

- GIVEN a guide introduces companion pages under `docs/guides/**/<parent>/`
- WHEN document lifecycle gates scan registry, naming, links, and size
- THEN the companion pages MUST be registered and link-valid
- AND the parent plus companion pages MUST remain on canonical governed paths

### Requirement: Tracked Generated Docs Must Stay Commit-Stable

Tracked generated Markdown documents and generated status summaries in governed docs MUST store only
commit-stable provenance fields.

#### Scenario: tracked generated view omits render-time metadata

- GIVEN a tracked generated Markdown view under `docs/`
- WHEN the repository refreshes that view for commit
- THEN the stored Markdown MUST NOT embed render-time dates or timestamps
- AND any volatile provenance MUST stay in runtime or state artifacts instead of the committed doc

#### Scenario: tracked status summary renders retained report identity

- GIVEN a governed document contains a generated status auto block
- WHEN the repository refreshes that block for commit
- THEN the stored summary MUST include only retained evidence fields such as status, end time,
  report commit, and report dirty state
- AND it MUST NOT embed the checkout's current Git `HEAD` or any equivalent self-referential value

#### Scenario: freshness comparison stays outside the stored artifact

- GIVEN an operator wants to know whether retained test evidence matches the checkout under review
- WHEN that comparison is made
- THEN the comparison MAY happen at render time or review time
- AND the tracked governed document itself MUST remain stable after commit

### Requirement: Oversized Architecture Guides Split On Semantic Boundaries

Governed architecture guides that split into companion documents MUST preserve the original
entrypoint and MUST refresh dependent navigation surfaces together.

#### Scenario: compilation and runtime concerns are split into companion guides

- GIVEN a governed architecture guide mixes compilation/cache content with runtime lifecycle
  diagnostics
- WHEN maintainers split the guide into companion documents
- THEN the original path MUST remain the entrypoint for its topic family
- AND the new companion document MUST carry its own metadata and reading order
- AND registry, index, and appendix references MUST refresh in the same change

### Requirement: Helper Inventory Surfaces Expose Canonical Git Cleanup Entrypoints

Canonical helper inventory documents MUST expose repo-standard local-first git cleanup commands once
those commands become the endorsed worktree closeout path.

#### Scenario: scripts helper inventory publishes task-ref archive cleanup

- GIVEN `di-effect repo task-branch archive-refs` is the repo-standard command for archiving
  finished local task refs before optional deletion
- WHEN maintainers refresh the canonical helper inventory for git automation
- THEN that inventory MUST list the command in the matching Git helper section
- AND the stored description MUST stay aligned with the same local-first archive-then-delete
  semantics used by the canonical runbook surfaces
- AND maintainers MUST NOT rewrite unrelated helper descriptions just to publish that entry

### Requirement: DocOS Registry Materialization Is Clock-Stable

DocOS registry materialization MUST keep generated registry outputs deterministic across
wall-clock-only changes, and MUST update generated freshness dates only when the registry content
itself changes.

#### Scenario: check mode ignores date-only clock drift

- GIVEN the tracked DocOS registry outputs already match the current document inventory
- AND the current wall-clock date differs from the existing generated registry date
- WHEN `di-effect docs sync registry --check` runs
- THEN the check MUST pass without rewriting the generated date fields
- AND hosted CI MUST NOT fail solely because local closeout and hosted policy ran on different dates

#### Scenario: content drift still updates freshness date

- GIVEN the document inventory, taxonomy, redirects, or registry records change
- WHEN maintainers regenerate the DocOS registry outputs
- THEN the generated registry date fields MAY update to the active run date
- AND the check mode MUST still report the registry outputs as out of date before regeneration

#### Scenario: full DocOS catalog projection stays synchronized before publication

- GIVEN tracked documentation changes add, remove, or resize governed document entries
- WHEN full policy validates DocOS control artifacts before protected branch publication
- THEN `docs/_meta/catalog.json` MUST match the output of `di-effect docs artifacts control`
- AND protected branch publication MUST fail until the tracked catalog projection is synchronized

#### Scenario: full DocOS registry projections stay synchronized before publication

- GIVEN tracked documentation changes add, remove, rename, or resize governed document entries
- WHEN full policy validates DocOS control artifacts before protected branch publication
- THEN `docs/_meta/registry.toml` MUST match the output of `di-effect docs sync registry`
- AND `docs/operations/registry-guide.md` MUST match the regenerated registry guide
- AND `docs/_meta/catalog.json` MUST match the output of `di-effect docs artifacts control`
- AND `docs/_generated/all_docs.rst` MUST match the output of `di-effect docs toctree`
- AND protected branch publication MUST fail until those tracked DocOS projections are synchronized

### Requirement: Decision Record Governance

The document lifecycle system MUST govern ADR and DEC primary records with one checked lifecycle for
metadata, semantic decision versions, ledger impact text, canonical machine-readable frontmatter,
supersession, DocOS registry classification, and implementation-link traceability.

#### Scenario: ADR and DEC records share lifecycle checks

- GIVEN a primary ADR or DEC record under `docs/decisions/adr/accepted/`,
  `docs/decisions/adr/archive/`, `docs/decisions/dec/accepted/`, or `docs/decisions/dec/archive/`
- WHEN repository documentation quality gates validate decision records
- THEN the record MUST expose required body metadata, `Decision Version`, `Decision Change Date`,
  `Record Review Date`, and a newest-first `Decision Change Ledger`
- AND the latest `Decision Change Ledger` row MUST match `Decision Version` and
  `Decision Change Date`
- AND every `Decision Change Ledger` row MUST expose `Version`, `Date`, `Change Class`,
  `Authority Delta`, `Impact`, and `Evidence` cells
- AND primary ADR and DEC frontmatter MUST expose the canonical decision-specific fields `id`,
  `kind`, `status`, `owner`, `date`, `decision_version`, `decision_changed`, `record_reviewed`,
  `summary`, `supersedes`, `superseded_by`, and `links`
- AND primary ADR and DEC frontmatter fields MUST appear in that canonical order
- AND primary ADR and DEC frontmatter MUST be followed by exactly one blank line before the H1
- AND frontmatter `date`, `decision_version`, `decision_changed`, and `record_reviewed` MUST match
  body metadata
- AND frontmatter `supersedes` and `superseded_by` MUST normalize to the same decision IDs as body
  metadata
- AND primary ADR and DEC frontmatter MUST reject old generic DocOS primary headers such as
  `Status`, `Date`, or `updated`

#### Scenario: Decision ledger evidence is concrete

- GIVEN a primary ADR or DEC record under `docs/decisions/adr/accepted/`,
  `docs/decisions/adr/archive/`, `docs/decisions/dec/accepted/`, or `docs/decisions/dec/archive/`
- WHEN repository documentation quality gates validate the `Decision Change Ledger`
- THEN every evidence cell MUST identify concrete support such as a body section, OpenSpec change or
  spec, proof output, registry artifact, or review artifact
- AND generic tokens such as `Decision body`, `test`, `unit test`, `todo`, `-`, or
  `Automated metadata update.` MUST be rejected
- AND exact broad-only body anchors such as `[Decision](#decision)`, `[Context](#context)`,
  `[Summary](#summary)`, or `[Evidence](#evidence)` MUST be rejected
- AND parsed body anchors, repository paths, and repository path anchors in evidence MUST resolve
- AND external URLs MUST NOT satisfy ledger evidence
- AND existing-record validation and decision-update authoring MUST use the same generic,
  under-specific, and reference-resolution classifiers

#### Scenario: Decision ledger authority delta is specific

- GIVEN a primary ADR or DEC record under `docs/decisions/adr/accepted/`,
  `docs/decisions/adr/archive/`, `docs/decisions/dec/accepted/`, or `docs/decisions/dec/archive/`
- WHEN repository documentation quality gates validate the `Decision Change Ledger`
- THEN every Authority Delta cell MUST state the concrete ruling, boundary, enforcement, or
  generated-artifact change
- AND placeholder or maintenance-only values such as `update`, `metadata update`, `doc update`,
  `version bump`, or `record maintenance` MUST be rejected

#### Scenario: Decision ledger impact is explicit

- GIVEN a primary ADR or DEC record under `docs/decisions/adr/accepted/`,
  `docs/decisions/adr/archive/`, `docs/decisions/dec/accepted/`, or `docs/decisions/dec/archive/`
- WHEN repository documentation quality gates validate the `Decision Change Ledger`
- THEN every Impact cell MUST state the downstream authority, review, implementation, registry, or
  generated-surface effect of that ledger event
- AND empty, placeholder, or under-specific values such as `impact`, `todo`, `none`, or `no impact`
  MUST be rejected

#### Scenario: supersession is graph-checked

- GIVEN an accepted decision record supersedes another decision record
- WHEN decision integrity validation runs
- THEN every `Supersedes` edge MUST reference an existing superseded record
- AND every superseded record MUST declare the reverse `Superseded By` edge
- AND the supersession graph MUST NOT contain cycles

#### Scenario: DocOS registry reflects decision metadata

- GIVEN a primary ADR or DEC record is synchronized into `docs/_meta/registry.toml`
- WHEN DocOS registry synchronization runs
- THEN the registry row MUST use type `decision`
- AND the registry domain MUST match the record family
- AND the registry status MUST match the decision-record body metadata
- AND the registry row MUST include required extended schema fields for catalog and portal
  projections

#### Scenario: implementation links are bidirectional

- GIVEN an accepted ADR or DEC binds concrete packages, tools, specs, configs, or operational
  directories
- WHEN decision implementation-link validation runs
- THEN the decision-to-implementation table MUST include that decision
- AND each implementation path MUST have a reverse row that references the same decision
- AND the reverse implementation-link table MUST be generated from the forward table in canonical
  path order
- AND the authored forward row MUST include concrete impact text for the listed implementation paths
- AND generic placeholders such as `Governs ADR-001 implementation paths.`,
  `Governs DEC-001 implementation paths.`, `todo`, or `-` MUST be rejected

#### Scenario: Decision ledger evidence is typed by change class

- GIVEN a primary ADR or DEC record under `docs/decisions/adr/accepted/`,
  `docs/decisions/adr/archive/`, `docs/decisions/dec/accepted/`, or `docs/decisions/dec/archive/`
- WHEN repository documentation quality gates validate the `Decision Change Ledger`
- THEN parsed ledger evidence references MUST be classified as `body-anchor`, `repo-path`,
  `repo-path-anchor`, `openspec-change`, `openspec-spec-scenario`, `test-proof`, or
  `registry-artifact`
- AND `Accepted` rows MUST include body evidence
- AND `Amended` and `Clarified` rows MUST include body, repository, or specification evidence
- AND `Mechanized` rows MUST include code, specification, proof, registry, generated-artifact, or
  specific non-broad body evidence
- AND `Superseded` rows MUST include supersession body or registry evidence

#### Scenario: Decision ledger authority delta follows change class

- GIVEN a primary ADR or DEC record under `docs/decisions/adr/accepted/`,
  `docs/decisions/adr/archive/`, `docs/decisions/dec/accepted/`, or `docs/decisions/dec/archive/`
- WHEN repository documentation quality gates validate the `Decision Change Ledger`
- THEN every Authority Delta cell MUST be checked against its `Change Class`
- AND `Accepted` rows MUST name the initial ruling
- AND `Amended` rows MUST name the changed ruling or boundary
- AND `Clarified` rows MUST name the precision added to the existing ruling
- AND `Mechanized` rows MUST name the enforcement, proof, or generated surface
- AND `Superseded` rows MUST name the authority transfer

### Requirement: Decision Record Automation

ADR and DEC governance MUST derive navigational and machine-readable decision artifacts from primary
records and the tracked decision-family registry, MUST keep decision update mechanics under one
authoring command surface, and MUST keep documentation quality checks read-only unless a check
explicitly operates on derived artifacts.

#### Scenario: decision update lives on the authoring surface

- GIVEN an operator needs to record a new ADR or DEC semantic version
- WHEN the operator invokes the canonical command-plane surface
- THEN the public command MUST be `di-effect docs decision update`
- AND `di-effect docs check quality` MUST NOT expose a mutating `decision-update` subcommand
- AND the update runtime MUST live outside the documentation quality-check namespace

#### Scenario: decision authoring exposes complete lifecycle commands

- GIVEN an operator needs to create, supersede, archive, refresh, audit, or trace ADR/DEC records
- WHEN the operator uses the canonical decision authoring surface
- THEN `di-effect docs decision create` MUST create primary records from the shared ADR/DEC schema
- AND `di-effect docs decision supersede` MUST update the supersession graph and archive the old
  record in one operation
- AND `di-effect docs decision archive` MUST move only already-superseded records
- AND `di-effect docs decision refresh` MUST synchronize generated ADR/DEC indexes, dependency maps,
  knowledge graph, changelog, and machine manifest
- AND `di-effect docs decision check` MUST run the complete ADR/DEC gate bundle without requiring
  callers to remember each individual quality command
- AND `di-effect docs decision report` MUST emit a read-only closeout report over decision records,
  generated-artifact drift, graph edges, governance docs, and required gate commands
- AND `di-effect docs decision trace` MUST emit a read-only filtered graph report

#### Scenario: supersede and archive use the decision transaction planner

- GIVEN an operator invokes `di-effect docs decision supersede` or `di-effect docs decision archive`
- WHEN the command plans the lifecycle operation
- THEN primary-record writes, archive moves, old-path deletes, and generated artifact refreshes MUST
  be represented in one text transaction plan
- AND dry-run MUST emit the planned write/delete diff and generated-artifact preflight without
  mutating files
- AND apply mode MUST roll back already-applied writes and deletes if a later transaction step fails

#### Scenario: decision update preserves historical ledger rows

- GIVEN an ADR or DEC already has a Decision Change Ledger row for the current version
- WHEN the decision update command records a new semantic version
- THEN the command MUST prepend the new row after the ledger header
- AND prior ledger rows MUST remain present below the new row
- AND generated decision artifacts MUST still refresh after the update unless explicitly disabled

#### Scenario: decision update rejects ambiguous or regressive ledger events

- GIVEN an operator invokes the decision update command
- WHEN the requested version is malformed, not greater than the current version, already present in
  the Decision Change Ledger, or inconsistent with the canonical `--bump` policy
- THEN the command MUST fail without editing the record
- AND the command MUST compute the next version when `--version` is omitted and the current version
  plus `--bump` policy are valid
- AND the command MUST also fail when change class, authority delta, evidence, or materialized
  impact text is absent or invalid

#### Scenario: decision update requires a matching source version

- GIVEN an operator invokes the decision update command for an ADR or DEC
- WHEN `--from-version` is missing, malformed, or different from the record's current
  `Decision Version`
- THEN the command MUST fail without editing the record
- AND no generated decision artifact refresh MUST run

#### Scenario: decision update dry-run validates without writing

- GIVEN an operator invokes the decision update command with `--dry-run`
- WHEN all semantic update inputs are valid
- THEN the command MUST report the record path and version transition
- AND the primary record MUST remain unchanged
- AND no generated decision artifact refresh MUST run

#### Scenario: decision update rejects invalid ledger authority and evidence

- GIVEN an operator invokes the decision update command for an ADR or DEC
- WHEN authority delta or evidence contains only a known placeholder, generic non-evidence token,
  broad-only body anchor, unresolved repository reference, or external URL
- THEN the command MUST fail before writing a Decision Change Ledger row
- AND the operator MUST provide a concrete body, spec, proof, registry, or review artifact reference
  instead

#### Scenario: decision update emits canonical Markdown structure

- GIVEN an ADR or DEC primary record contains canonical frontmatter and a Decision Change Ledger
- WHEN `di-effect docs decision update` records a new semantic decision version
- THEN empty frontmatter scalar fields MUST render without trailing whitespace
- AND the generated frontmatter block MUST be separated from the H1 by one blank line
- AND the inserted Decision Change Ledger row MUST be rendered with the surrounding table in a
  consistent canonical shape
- AND prior ledger rows MUST remain present below the new latest row

#### Scenario: generated decision artifacts derive machine metadata from frontmatter

- GIVEN an ADR or DEC primary record contains canonical frontmatter and matching body metadata
- WHEN generated README indexes and dependency maps are synchronized
- THEN record status, semantic version, decision change date, and record review date MUST be derived
  from frontmatter
- AND body metadata MUST remain a validated human-readable mirror rather than the machine source
- AND generated machine projections MUST derive record state from primary frontmatter rather than
  rendered README or index tables

#### Scenario: decision update is a local text transaction

- GIVEN an operator invokes `di-effect docs decision update` for an ADR or DEC
- WHEN the requested semantic update is valid
- THEN the command MUST build the next primary-record text before writing
- AND it MUST validate the generated ledger row and derived artifact plan before writing
- AND it MUST apply the primary record plus generated decision artifacts through local temp-file
  replacement
- AND write failure MUST roll back already-applied text files where possible

#### Scenario: decision update dry-run emits diff without artifact writes

- GIVEN an operator invokes `di-effect docs decision update --dry-run`
- WHEN all semantic update inputs are valid
- THEN the command MUST emit the record path, version transition, and unified diff for the planned
  primary-record write
- AND the primary record MUST remain unchanged
- AND generated decision artifacts MUST NOT be written

#### Scenario: changed decision semantic diffs are guarded

- GIVEN ADR or DEC primary records changed relative to a selected Git base ref or the latest local
  commit
- WHEN `di-effect docs check quality decision-version-guard` runs
- THEN review-date-only refreshes MAY pass without a ledger row
- AND new primary records MUST start at `Decision Version` `1.0` with a matching initial ledger row
- AND semantic version changes MUST advance body and frontmatter clocks together
- AND semantic version changes MUST prepend exactly one newest ledger row while preserving older
  ledger rows
- AND the default base resolution MUST inspect worktree diffs first, then the latest commit, before
  falling back to `HEAD`
- AND arbitrary ledger rewrites, version regressions, and split body/frontmatter clocks MUST fail

#### Scenario: decision create emits canonical initial records

- GIVEN an operator needs to create an ADR or DEC primary record
- WHEN the operator invokes `di-effect docs decision create`
- THEN the command MUST create canonical decision frontmatter, body metadata, and an initial `1.0`
  ledger row with impact text
- AND the command MUST allocate the next record id unless an explicit id is provided
- AND generated decision artifacts MUST refresh unless explicitly disabled
- AND `--dry-run` MUST validate and report the target path without writing

#### Scenario: decision authoring reports precheck summaries

- GIVEN an operator invokes `di-effect docs decision create`, `update`, or `refresh`
- WHEN the command validates or plans a local text transaction
- THEN terminal output MUST summarize the prechecked record path, version transition or artifact
  kinds, and planned file count where applicable
- AND dry-run output MUST report the planned text transaction without writing primary records or
  generated artifacts

#### Scenario: generated decision graph stays derived

- GIVEN ADR and DEC primary records and implementation-link registries exist
- WHEN `di-effect docs check quality decision-artifacts --update-derived` runs
- THEN it MUST generate `docs/_generated/decision-graph.md`
- AND the graph MUST link records to supersession, decision references, implementation links,
  specification references, and evidence paths
- AND the graph MUST render an edge summary and edge inventory grouped by relationship type with
  reviewer-facing impact text
- AND the graph MUST remain a derived projection rather than a primary authority source

#### Scenario: generated decision changelog stays derived

- GIVEN ADR and DEC primary records contain `Decision Change Ledger` rows
- WHEN `di-effect docs check quality decision-artifacts --update-derived` runs
- THEN it MUST generate `docs/_generated/decision-changelog.md`
- AND the changelog MUST project record, family, version, class, authority delta, impact, and
  evidence from primary ledger rows
- AND the changelog MUST remain a derived projection rather than a primary authority source

#### Scenario: decision graph exposes review lenses

- GIVEN ADR and DEC primary records and implementation-link registries exist
- WHEN `di-effect docs check quality decision-artifacts --update-derived` runs
- THEN `docs/_generated/decision-graph.md` MUST include generated review lenses
- AND those lenses MUST group the derived graph by authority family, package targets, process
  surfaces, and supersession movement
- AND the lenses MUST remain derived projections rather than primary authority

#### Scenario: decision closeout report is read-only

- GIVEN ADR and DEC primary records and generated decision artifacts exist
- WHEN `di-effect docs decision report` runs
- THEN the report MUST summarize primary record counts, graph edge counts, generated artifact drift,
  ledger event counts, artifact findings, governance documents, and the ADR/DEC closeout gate bundle
- AND the command MUST fail when generated decision artifacts are stale or artifact planning reports
  findings
- AND `--report-json` MUST write a schema-versioned machine report when requested
- AND the command MUST NOT mutate primary records or generated artifacts

#### Scenario: decision graph trace is queryable

- GIVEN ADR and DEC primary records and generated graph edges exist
- WHEN `di-effect docs decision trace` runs with record, package, process-surface, edge-type, or
  target-substring filters
- THEN the command MUST report matching graph edges with source, target, surface, edge type, and
  role plus impact text
- AND empty matches or invalid limits MUST fail as actionable diagnostics
- AND `--report-json` MUST write a schema-versioned machine trace report when requested
- AND the command MUST NOT mutate primary records or generated artifacts

#### Scenario: decision read models expose machine reports

- GIVEN ADR and DEC review automation needs closeout, staleness, drift, spot-check, trace, or
  evidence-bundle data
- WHEN a decision read-model command is invoked with `--report-json`
- THEN the command MUST write a JSON object with `schema_version`, `report_type`, and status fields
- AND the JSON output MUST represent the same records, graph edges, findings, and artifact drift
  summarized in the terminal report
- AND writing the JSON report MUST NOT mutate primary decision records or generated decision
  artifacts

#### Scenario: decision artifact families keep separate roles

- GIVEN ADR and DEC family artifacts exist
- WHEN decision artifact validation runs
- THEN README files MUST remain landing guides with generated family-summary blocks only
- AND README files MUST NOT contain generated index or dependency-map blocks
- AND record indexes MUST own generated record-list blocks
- AND dependency maps MUST own generated dependency-map blocks
- AND implementation-link registries MUST own authored forward links plus derived reverse links
- AND the generated graph MUST own cross-family traceability
- AND the generated changelog MUST own cross-family ledger event projection
- AND the generated decision-record manifest MUST own machine-readable family and primary-record
  projection
- AND disposable generated JSON outputs MUST remain ignored unless a generated JSON file is declared
  as a tracked decision contract

#### Scenario: task closeout reports decision surface risk

- GIVEN local task closeout integrates a branch that touches ADR or DEC surfaces
- WHEN `di-effect repo task-branch closeout` completes locally
- THEN the closeout summary MUST report changed primary records, generated artifacts,
  implementation-link registries, governance docs, metadata artifacts, and ledger events
- AND the summary MUST classify risk labels from the changed decision-surface categories
- AND local closeout MUST NOT publish `task/*` or `integration/*` branches remotely

#### Scenario: decision record templates share the governed authoring contract

- GIVEN ADR and DEC template files exist under their family `templates/` directories
- WHEN `di-effect docs check quality decision-family-symmetry` runs
- THEN each family MUST expose its canonical template file
- AND template sample record identifiers MUST use the real three-digit shape such as `ADR-000` or
  `DEC-000`
- AND the body metadata block immediately after the template H1 MUST appear in the canonical family
  order
- AND ADR-specific metadata fields MUST remain registered as ADR-only extensions
- AND template drift MUST fail before a copied template can create inconsistent primary records

#### Scenario: decision authoring commands converge body metadata order

- GIVEN an ADR or DEC is created or semantically updated through `di-effect docs decision`
- WHEN the command writes the primary record
- THEN the body metadata block MUST place `Record Review Date` after `Decision Change Date`
- AND `Decision Version`, `Decision Change Date`, and `Record Review Date` MUST remain distinct
  lifecycle clocks
- AND update operations MUST preserve semantic ledger history while normalizing metadata order

#### Scenario: decision metadata order is enforced on primary records

- GIVEN ADR and DEC primary records exist under `docs/decisions/adr/accepted`,
  `docs/decisions/adr/archive`, `docs/decisions/dec/accepted`, and `docs/decisions/dec/archive`
- WHEN `di-effect docs check quality adr-metadata` or `di-effect docs check quality dec-metadata`
  runs
- THEN the first body metadata block after the H1 MUST appear in canonical family order
- AND existing primary records MUST be normalized without changing decision versions, decision
  dates, or ledger history

#### Scenario: decision path classifiers use canonical decision roots

- GIVEN repository tooling classifies governed docs SSOT paths or task closeout decision surfaces
- WHEN it evaluates ADR or DEC family paths
- THEN the governed docs SSOT prefixes MUST include `docs/decisions/adr/` and
  `docs/decisions/dec/`
- AND task closeout primary-record classification MUST recognize records only under canonical
  `docs/decisions/<family>/{accepted,archive}/<family>-NNN-*.md` roots
- AND retired top-level `docs/adr/` or `docs/dec/` roots MUST NOT remain canonical classifier
  outputs

### Requirement: Decision Record Family Governance

ADR and DEC decision-record families MUST use one shared family contract for governed layout,
generated artifact placement, and quality-gate coverage.

#### Scenario: decision family registry is the machine contract

- GIVEN ADR and DEC decision-record families are governed under `docs/`
- WHEN tooling resolves family roots, metadata order, template paths, generated artifact paths,
  authority terms, forbidden fields, or cross-family reference roles
- THEN it MUST resolve them from `docs/_meta/decision_families.toml`
- AND `di-effect docs check quality decision-family-symmetry` MUST fail when the tracked registry is
  missing, malformed, or no longer declares the canonical ADR and DEC family set
- AND tooling MUST NOT synthesize ADR/DEC family contracts from private fallback rows when the
  tracked registry is missing

#### Scenario: ADR and DEC expose matching family surfaces

- GIVEN ADR and DEC primary record families under `docs/`
- WHEN `di-effect docs check quality decision-family-symmetry` validates the repository
- THEN each family MUST declare a landing README, accepted directory, archive directory, template
  directory, generated index, dependency map, and implementation link registry
- AND each family MUST use the same canonical decision frontmatter schema
- AND each family README and template MUST expose the same authoring command surface and required
  ADR/DEC quality gates
- AND the tracked decision-family registry MUST declare the family roots, template paths, generated
  artifact placement, body metadata order, authority surface, authority boundary, authority terms,
  forbidden fields, and cross-family reference roles
- AND family-local report directories such as `docs/decisions/adr/reports` MUST fail the gate

#### Scenario: decision-family registry governs family contracts

- GIVEN `docs/_meta/decision_families.toml` exists
- WHEN decision-family symmetry validation runs
- THEN the registry MUST declare schema version, ADR and DEC rows in canonical order, unique family
  ids, unique prefixes, required path keys, metadata field order, authority surface, authority
  boundary, authority terms, forbidden fields, and cross-family reference roles
- AND the tooling family contract MUST be projected from that registry rather than hard-coded
  ADR/DEC constants
- AND missing or malformed registry content MUST fail the family-symmetry gate

#### Scenario: decision machine contracts have schema artifacts

- GIVEN the decision-family registry and decision-record manifest are tracked machine-readable
  contracts
- WHEN decision artifact validation plans generated outputs
- THEN `resources/schema/docos/decision-family-registry.schema.json` MUST exist
- AND `resources/schema/docos/decision-record-manifest.schema.json` MUST exist
- AND missing schema artifacts MUST be reported as decision artifact findings before closeout

#### Scenario: decision-record manifest is generated and tracked

- GIVEN ADR and DEC primary records and the decision-family registry exist
- WHEN generated decision artifacts are refreshed
- THEN `docs/_meta/decision_record_manifest.json` MUST render a normalized family and record
  projection
- AND the manifest MUST be treated as a tracked generated contract
- AND `di-effect docs decision refresh --check` MUST fail when the manifest is missing or stale

#### Scenario: decision artifacts refresh through the decision command surface

- GIVEN ADR or DEC primary records have changed
- WHEN a maintainer runs `di-effect docs decision refresh`
- THEN generated ADR/DEC indexes and dependency maps MUST synchronize from the shared family
  contract
- AND dependency maps MUST include derived impact text for each decision-reference row
- AND `docs/_generated/decision-changelog.md` MUST synchronize as the cross-family ledger event
  projection
- AND `docs/_generated/decision-coverage-matrix.md` MUST synchronize as the cross-family typed
  evidence, impact-category, ledger, and graph coverage projection
- AND `docs/_meta/decision_record_manifest.json` MUST synchronize as a machine-readable projection
  of the tracked family registry and primary record metadata
- AND `di-effect docs decision refresh --check` MUST validate the same generated artifacts without
  rewriting files

#### Scenario: decision ledger impact and evidence are typed in generated views

- GIVEN ADR and DEC primary records contain `Decision Change Ledger` rows
- WHEN generated decision artifacts are refreshed
- THEN the generated changelog MUST include an impact category for each ledger event
- AND the generated changelog MUST include typed evidence coverage for each ledger event
- AND the generated coverage matrix MUST include each primary record's ledger classes, evidence
  types, impact categories, graph edge types, and coverage state
- AND missing or stale changelog or coverage-matrix output MUST fail
  `di-effect docs decision refresh --check`

#### Scenario: structural decision conflicts are blocking

- GIVEN ADR and DEC primary records exist
- WHEN `di-effect docs check quality decision-conflicts` validates the repository
- THEN duplicate primary record ids across accepted/archive paths MUST fail
- AND accepted/archive path placement MUST match the record status
- AND accepted records MUST NOT have latest `Decision Change Ledger` class `Superseded`
- AND superseded records MUST have latest `Decision Change Ledger` class `Superseded`
- AND supersession targets MUST not contradict accepted/superseded status

#### Scenario: closeout policy gates stay aligned

- GIVEN the decision closeout report declares required ADR/DEC quality gates
- WHEN `di-effect docs check quality decision-family-symmetry` validates governance surfaces
- THEN every required `decision-*` quality gate in the closeout bundle MUST be present in the docs
  policy catalog
- AND changed-scope docs policy MUST include structural decision conflict checks
- AND changed-scope docs policy MUST include decision drift review for ADR/DEC surfaces

#### Scenario: decision transaction command is dry-run first

- GIVEN an operator invokes `di-effect docs decision transaction` for an ADR or DEC
- WHEN `--apply` is omitted
- THEN the command MUST validate and report the same semantic update plan as
  `di-effect docs decision update --dry-run`
- AND it MUST report typed evidence coverage and impact category preflight
- AND it MUST NOT write primary records or generated artifacts
- WHEN `--apply` is present
- THEN the command MUST apply through the canonical decision update transaction runtime

#### Scenario: AI-shaped ledger placeholders are rejected

- GIVEN an ADR or DEC ledger row, update input, or transaction input contains placeholder wording
- WHEN decision-record metadata or authoring validation runs
- THEN ledger Authority Delta, Impact, and Evidence cells containing phrases such as `todo`, `tbd`,
  `placeholder`, `lorem ipsum`, `as an ai`, or `ai-generated` MUST fail
- AND the finding MUST point at the specific ledger cell or CLI option

#### Scenario: decision boundary is mechanically checked

- GIVEN ADR and DEC primary records are present
- WHEN `di-effect docs check quality decision-boundary` validates the repository
- THEN ADR records MUST classify architecture, runtime, kernel, package, contract, or invariant
  authority
- AND DEC records MUST classify tooling, process, collaboration, command-plane, OpenSpec, registry,
  or operational authority
- AND DEC records MUST NOT declare ADR-only body metadata such as `Priority` or `Constraints`

#### Scenario: version-history tables are semantic rather than empty scans

- GIVEN governed documentation contains a `## Version History` section
- WHEN `di-effect docs check quality version-history` validates selected documentation
- THEN the check MUST parse Version History tables instead of reporting success from selection alone
- AND rows MUST use unique `major.minor` versions
- AND rows MUST be ordered newest-first by version and date

#### Scenario: governance closeout documents stay consistent

- GIVEN the ADR/DEC closeout plan declares that no correctness backlog remains
- WHEN `di-effect docs check quality decision-family-symmetry` validates the repository
- THEN the active system audit MUST NOT expose a residual-watch-item section as an active backlog
- AND the closeout plan MUST describe completed local closeout state rather than pre-closeout
  instructions

### Requirement: Catalog Navigation Preserves Collection Reading Order

DocOS catalog navigation generation MUST honor collection-defined reading order for documents that
belong to a collection, while keeping deterministic fallback ordering for documents outside any
collection reading path.

#### Scenario: collection entries order zone navigation

- GIVEN `docs/_meta/catalog.json` contains existing catalog entries and collection entries
- WHEN `di-effect docs artifacts toctree` generates the catalog navigation
- THEN documents listed in a collection MUST appear in that collection order within their catalog
  zone
- AND collection entry paths with a leading `docs/` prefix MUST match catalog-relative paths
- AND collection entry fragment anchors MUST NOT prevent matching the underlying document
- AND catalog documents not listed in a collection MUST remain sorted by path after
  collection-ordered documents in the same zone

#### Scenario: full docs toctree projection stays synchronized before publication

- GIVEN tracked documentation files change across the protected publication range
- WHEN full documentation policy validates generated toctree projections
- THEN `docs/_generated/all_docs.rst` MUST match the output of `di-effect docs toctree`
- AND protected branch publication MUST fail until that tracked generated projection is synchronized

### Requirement: Exploratory Studies Research Kernel

The documentation lifecycle MUST treat `docs/studies` as a non-normative research kernel whose live
content is compact, evidence-shaped, and explicitly separated from accepted SSOT, ADR, and OpenSpec
truth.

#### Scenario: studies content is compacted into judged research surfaces

- GIVEN exploratory study material under `docs/studies`
- WHEN maintainers restructure that surface
- THEN live study content MUST be organized into root, lifecycle, dossier, archive, and template
  roles
- AND retired bulk study trees MUST NOT remain as forwarding shells or compatibility aliases

#### Scenario: study conclusions require explicit promotion before becoming normative

- GIVEN a study dossier contains a conclusion that could affect architecture, policy, or runtime
  behavior
- WHEN maintainers want that conclusion to become accepted project truth
- THEN the conclusion MUST be promoted through the relevant governed SSOT, ADR, or OpenSpec surface
- AND the study dossier MUST remain non-normative evidence until that promotion completes

#### Scenario: studies build through the governed documentation proof lane

- GIVEN `docs/studies` changes affect the published documentation surface
- WHEN maintainers refresh DocOS artifacts and run the documentation proof lane
- THEN registry, catalog, toctree, Markdown, link, and Sphinx build checks MUST pass without relying
  on study-specific exception shells

### Requirement: Decision Governance Reports Detect Post-Closeout Drift

ADR/DEC governance MUST expose read-only review reports that identify semantic aging, changed
implementation/spec targets, and high-authority record quality without mutating primary decision
records.

#### Scenario: staleness report identifies stale and dangling evidence

- GIVEN ADR and DEC primary records exist
- WHEN `di-effect docs decision staleness` runs
- THEN the report MUST count records whose `Record Review Date` exceeds the configured review window
- AND it MUST report decision edges that reference archived OpenSpec change paths
- AND it MUST report missing repository-local implementation, spec, evidence, or registry targets
- AND it MUST NOT mutate primary records or generated decision artifacts

#### Scenario: drift radar maps changed targets to governing decisions

- GIVEN changed repository paths can be resolved between a base ref and a head ref
- WHEN `di-effect docs decision drift` runs
- THEN changed implementation, OpenSpec, evidence, and command targets MUST map back to governing
  ADR/DEC graph edges
- AND the report MUST recommend record review or semantic version updates when changed paths touch
  governed targets
- AND the command MUST support an explicit fail-on-findings mode for blocking review workflows

#### Scenario: trace exposes grouped decision lenses

- GIVEN the derived ADR/DEC decision graph exists
- WHEN `di-effect docs decision trace` runs
- THEN command references MUST be first-class graph edges
- AND the trace command MUST support command and OpenSpec capability filters
- AND the trace command MUST summarize matches by package, command, OpenSpec capability, process
  surface, or record when requested

#### Scenario: authoring dry-run reports generated artifact preflight

- GIVEN an operator invokes `di-effect docs decision create --dry-run`,
  `di-effect docs decision update --dry-run`, or `di-effect docs decision transaction`
- WHEN generated artifact refresh is enabled
- THEN the dry-run MUST plan affected generated decision artifacts without writing them
- AND it MUST include guidance for implementation-link impact text and concrete ledger evidence

#### Scenario: spot-check report covers high-authority decisions

- GIVEN high-authority ADR and DEC records govern current architecture and process boundaries
- WHEN `di-effect docs decision spot-check` runs without explicit record ids
- THEN the report MUST derive its default sample from accepted ADR and DEC primary records and the
  generated decision graph
- AND the default sample MUST prefer records with higher graph impact while preserving ADR and DEC
  family coverage
- AND explicit `--records` input MUST override the default sample
- AND it MUST report position, meaning, role, mechanism, and evidence columns for each sampled
  record

#### Scenario: authority overlap fails conservatively

- GIVEN an ADR or DEC primary record title, scope, or decision text appears to belong to the other
  decision family
- WHEN `di-effect docs check quality decision-boundary` runs
- THEN the gate MUST fail when other-family authority terms are present without own-family authority
  terms
- AND it MUST allow mixed wording when the owning ADR/DEC authority is explicit

#### Scenario: local closeout evidence bundle summarizes decision proof

- GIVEN ADR/DEC primary records and generated decision graph edges exist
- WHEN `di-effect docs decision evidence-bundle` runs
- THEN the command MUST write a repository-local bundle under `var/evidence/` by default
- AND explicit output paths MUST be relative repository paths under `var/evidence/`
- AND absolute paths or paths escaping `var/evidence/` MUST fail before writing the bundle
- AND `--report-json` MUST write a schema-versioned machine report when requested
- AND the bundle MUST summarize policy command, decision gates, trace samples, generated artifact
  drift, artifact findings, and latest ledger events
- AND the bundle MUST remain local evidence rather than tracked decision authority

### Requirement: Decision Governance Machine Schemas Are Enforced

Decision artifact validation MUST validate the tracked decision-family registry and the generated
decision-record manifest against their tracked machine schema contracts, and the generated manifest
MUST project the registry-owned family mechanics needed for ADR and DEC parity.

#### Scenario: registry and manifest schema violations block artifact success

- GIVEN the repository contains ADR/DEC decision-family and manifest schema files
- WHEN decision artifact validation plans generated artifacts
- THEN the family registry MUST be validated against the decision-family registry schema
- AND the generated decision-record manifest MUST be validated against the decision-record manifest
  schema
- AND the manifest family payloads MUST include registry-owned template, authority, index,
  dependency-map, required-field, forbidden-field, and cross-family reference-role fields
- AND schema violations MUST be reported as decision artifact findings before the artifact check can
  pass

### Requirement: Decision Review Report Schemas Are Enforced

Decision review reports that write optional JSON evidence MUST validate staleness, drift, and
spot-check report payloads against their tracked report schemas before writing.

#### Scenario: malformed review report payloads fail before persistence

- GIVEN a decision review command is invoked with `--report-json`
- AND the report type has a tracked report schema
- WHEN the report payload violates that schema
- THEN the command MUST fail before writing the JSON report
- AND the failure MUST identify the report type schema violation

### Requirement: Decision Review Evidence Is Persisted

Docs policy execution that runs decision review reports MUST write machine-readable staleness,
drift, and spot-check evidence under the governed reports tree.

#### Scenario: docs policy records review report JSON

- GIVEN docs-focused policy execution includes decision staleness, drift radar, and spot-check steps
- WHEN those steps run
- THEN the staleness step MUST pass
  `--report-json var/reports/governance/decision-staleness-report.json`
- AND the drift step MUST pass `--report-json var/reports/governance/decision-drift-radar.json`
- AND the spot-check step MUST pass
  `--report-json var/reports/governance/decision-spot-check-report.json`
- AND the resulting report paths MUST stay under the repository-governed `var/reports` tree

### Requirement: Catalog Navigation Helper Output Stays Outside Docs Source

DocOS catalog navigation helper output MUST materialize outside `docs/` by default. Docs
source-boundary and generated-view rules MUST be owned by repository artifact policy, and docs
checks MUST reject unregistered residue under the tracked generated-view surface.

#### Scenario: default catalog nav output uses runtime artifacts

- GIVEN `di-effect docs artifacts toctree` runs without an explicit `--output`
- WHEN the catalog navigation helper writes its output
- THEN the default output path MUST be `var/artifacts/docs/catalog_nav.rst`
- AND `docs/_generated/catalog_nav.rst` MUST NOT be created as a local helper artifact

#### Scenario: stale local catalog nav is docs boundary residue

- GIVEN `docs/_generated/catalog_nav.rst` exists as local generated residue
- WHEN docs structure-boundary checks run
- THEN the residue MUST be reported as a docs source-tree boundary violation
- AND the repair direction MUST point to `var/artifacts/docs/catalog_nav.rst`

#### Scenario: generated-view allowlist is artifact-policy owned

- GIVEN `.config/tooling/repo/artifacts.toml` declares docs source-boundary rules
- AND it declares the reviewable generated-view files allowed under `docs/_generated`
- WHEN docs structure-boundary checks evaluate `docs/_generated`
- THEN every file under `docs/_generated` MUST either match a declared reviewable generated-view
  path or be reported as docs source-tree boundary residue
- AND runtime-helper residue MUST direct repair to the configured runtime output under
  `var/artifacts/docs/`

### Requirement: Docs Physical Layout Is Artifact-Policy Owned

The governed docs source tree MUST expose only artifact-policy registered top-level entries,
metadata surfaces, generated views, and archive roots. Layout exceptions MUST be declared as policy,
not rediscovered through ad hoc checker constants.

#### Scenario: docs top-level entries are explicitly registered

- GIVEN `.config/tooling/repo/artifacts.toml` declares `docs.layout.top_level_entries`
- WHEN docs structure-boundary checks evaluate the `docs/` root
- THEN every direct `docs/` child MUST match that registered top-level inventory
- AND unregistered top-level files or directories MUST be reported as docs source-tree boundary
  residue

#### Scenario: docs metadata surfaces declare authority class

- GIVEN `.config/tooling/repo/artifacts.toml` declares `docs.meta.control_files`
- AND it declares `docs.meta.generated_projection_files`
- WHEN docs structure-boundary checks evaluate `docs/_meta`
- THEN every file under `docs/_meta` MUST be classified as either control metadata or generated
  metadata projection
- AND unclassified metadata files MUST be rejected instead of becoming a silent parallel registry

#### Scenario: archive roots use series directories

- GIVEN `.config/tooling/repo/artifacts.toml` declares docs archive roots and their allowed root
  index files
- WHEN docs structure-boundary checks evaluate those archive roots
- THEN archive records MUST live under a series directory below the archive root
- AND root-level archive files MUST be rejected unless the archive-root policy explicitly allows
  that filename as an index or landing surface

#### Scenario: docs runtime artifacts stay in var lifecycle surfaces

- GIVEN `.config/tooling/repo/artifacts.toml` declares the docs runtime artifact root, allowed root
  files, and allowed root directories under `var/artifacts/docs`
- WHEN var layout checks evaluate `var/artifacts/docs`
- THEN only those configured runtime docs artifact entries MAY appear at the root
- AND docs reports, docs caches, and reviewable generated projections MUST remain under
  `var/reports/`, `var/cache/`, and `docs/_generated/` respectively

### Requirement: Decision Conflict Tests Seed Decision Family Registry

Decision conflict validation tests that construct temporary repository records MUST seed the
decision-family registry before invoking registry-backed discovery.

#### Scenario: conflict fixtures preserve registry-backed coverage

- GIVEN a focused decision conflict test constructs ADR or DEC records in a temporary repository
- WHEN the test invokes decision conflict discovery
- THEN the temporary repository MUST contain the decision-family registry required by production
  discovery
- AND the test MUST continue to report expected status ledger conflicts and duplicate primary ids
  without relying on implicit directory discovery

### Requirement: Decision Tests Use Registry-Backed Families

Decision-record tests that create temporary ADR or DEC repositories MUST seed the tracked
decision-family registry before exercising discovery, authoring, integrity, or boundary checks.

#### Scenario: temporary decision repository matches production discovery

- GIVEN a test creates temporary ADR or DEC records outside the repository fixture
- WHEN the test runs registry-backed decision discovery or quality checks
- THEN the test MUST seed the decision-family registry for the temporary root
- AND the test MUST NOT rely on implicit directory discovery that production no longer accepts

### Requirement: Decision Version Guard Allows Evidence-Only Reference Repair

Decision version guarding MUST continue to block historical ledger semantic rewrites, but it MAY
allow maintenance edits that only update a ledger row evidence reference after a canonical
repository path moves.

#### Scenario: evidence path moves without semantic ledger changes

- GIVEN a decision ledger row already exists
- AND a code refactor moves the repository evidence path for that row
- WHEN maintainers update only the evidence cell for that ledger row
- THEN the decision version guard MUST allow the edit without requiring a semantic version bump
- AND decision integrity MUST still reject the edit if the new evidence reference does not resolve

#### Scenario: historical semantics remain protected

- GIVEN a decision ledger row already exists
- WHEN maintainers change the row version, date, change class, authority delta, impact, or order
- THEN the decision version guard MUST keep requiring the canonical decision-update transaction

### Requirement: DocOS Rebalance Applies Directory-Shape Policy

DocOS rebalance MUST apply tracked directory-shape thresholds to authored documentation while
excluding generated documentation from directory profile calculations.

#### Scenario: directory-shape findings are produced from tracked policy

- GIVEN the DocOS rebalance policy declares maximum directory depth, direct file count, and direct
  subdirectory count thresholds
- WHEN `di-effect docs rebalance` scans authored documentation
- THEN the report MUST include findings when directories exceed those thresholds
- AND the report summary MUST count those directory-shape findings separately from file-level merge,
  split, and depth findings

#### Scenario: generated docs are excluded before profile construction

- GIVEN the DocOS rebalance policy excludes generated documentation paths
- WHEN directory profiles are built
- THEN excluded generated paths MUST NOT contribute to file, depth, or child-directory counts

### Requirement: DocOS Uniqueness Applies Tracked Policy

DocOS uniqueness checks MUST consume the tracked uniqueness policy for defaults, filters,
normalization, and near-duplicate thresholds.

#### Scenario: policy filters exclude governed template families

- GIVEN the DocOS uniqueness policy declares skipped filenames or skipped path substrings
- WHEN the uniqueness runtime scans selected Markdown paths
- THEN skipped paths MUST NOT contribute to exact or near-duplicate findings
- AND intentionally templated documentation families MAY remain governed by their template review
  surface instead of the generic uniqueness check

#### Scenario: normalized near duplicates are reported

- GIVEN the DocOS uniqueness policy declares normalization patterns, a similarity threshold, and a
  minimum length-ratio threshold
- WHEN selected Markdown files normalize to the same or sufficiently similar text
- THEN the uniqueness runtime MUST report exact duplicates or near duplicates up to `max_pairs`
- AND comparisons below the minimum length ratio MUST NOT produce near-duplicate findings

### Requirement: Design-Prep Docs Metadata Residue Closes Through Validated Metadata Decisions

Tracked design-prep resolution decisions MUST absorb docs collection metadata only when retained
entries resolve to existing current documents, and MUST reject retained redirect metadata when its
targets are not valid in current `dev`.

#### Scenario: valid retained collection entries are absorbed selectively

- GIVEN retained design-prep collection metadata references a mix of existing and missing current
  documents
- WHEN the current metadata absorbs that retained design fact
- THEN only entries whose target documents exist in current `dev` MUST be added
- AND missing retained entries MUST remain evidence-only
- AND generated DocOS catalog output MUST be synchronized from the updated metadata

#### Scenario: invalid retained redirect table is rejected

- GIVEN retained design-prep redirect metadata contains route targets that do not exist in current
  `dev`
- WHEN tracked exact-path resolutions classify the retained redirect metadata with decision
  `rejected`
- THEN terminal accounting MUST convert that path to `closed_rejected`
- AND current redirect metadata MUST remain authoritative

### Requirement: Decision Graph Evidence Path Classification

Decision graph and decision staleness automation MUST classify evidence paths from explicit ledger
evidence cells rather than from historical ledger narration.

#### Scenario: Historical authority-delta links are not current evidence paths

- GIVEN an ADR or DEC `Decision Change Ledger` row contains repository-local path links in the
  `Authority Delta`, `Impact`, or other non-evidence cells
- AND the row `Evidence` cell points to current proof, body, registry, generated artifact, or review
  evidence
- WHEN generated decision graph or decision staleness automation derives evidence paths
- THEN it MUST derive evidence path edges from ledger `Evidence` cells only
- AND it MUST NOT treat non-evidence ledger cell links as evidence edges, stale evidence, or missing
  path references
- AND it MUST preserve the authored ledger history without rewriting historical rows

#### Scenario: Evidence-cell path links remain governed evidence

- GIVEN an ADR or DEC `Decision Change Ledger` `Evidence` cell contains a repository-local path link
- WHEN generated decision graph or decision staleness automation derives evidence paths
- THEN it MUST keep that path as a governed evidence edge
- AND decision staleness MUST still report that edge when the target path is missing

### Requirement: Provider-Discovered Project Documents Live At Repository Root

Repository-provider project documents MUST keep provider-discovered entrypoint files at the
repository root while DocOS registry and generated docs projections remain scoped to governed
documents under `docs/`.

#### Scenario: GitLab project documents use root convention files

- GIVEN the repository exposes project overview, license, CI/CD, release history, and contribution
  guidance to GitLab
- WHEN project-surface files are inspected
- THEN the canonical files MUST be `README.md`, `LICENSE`, `.gitlab-ci.yml`, `CHANGELOG.md`, and
  `CONTRIBUTING.md` at repository root
- AND `docs/` MUST NOT retain duplicate changelog or contribution-guide documents for those same
  subjects

#### Scenario: DocOS registry excludes superseded project-surface duplicates

- GIVEN `CHANGELOG.md` and `CONTRIBUTING.md` are root project surfaces
- WHEN DocOS registry, catalog, and toctree artifacts are regenerated
- THEN old docs paths such as `docs/operations/release/CHANGELOG.md` and
  `docs/onboarding/contributing.md` MUST NOT remain registered or generated
- AND release notes under `docs/operations/release/` MAY remain governed docs

#### Scenario: GitLab Wiki remains a navigation projection

- GIVEN GitLab Wiki content is maintained for project navigation
- WHEN Wiki content references repository guidance
- THEN it MUST point back to tracked root project surfaces and the docs index
- AND it MUST NOT become a second canonical source for contribution, release, license, README, or
  CI/CD truth

### Requirement: Markdown Format Gates Use Canonical Formatter Semantics

Repository Markdown format gates MUST evaluate tracked Markdown files using the repository-owned
formatter wrapper and MUST require hosted docs mdformat failures on live OpenSpec spec files to be
closed by `di-effect docs format markdown`.

#### Scenario: hosted docs mdformat failure names live OpenSpec specs

- GIVEN a hosted docs or policy job reports live OpenSpec spec files as not formatted
- WHEN the drift is repaired
- THEN maintainers MUST run `di-effect docs format markdown` on the reported spec files
- AND the repair MUST NOT use raw `mdformat` or hand-edit Markdown spacing to bypass repository
  formatter semantics

#### Scenario: pre-push full policy reports live OpenSpec spec format drift

- GIVEN protected branch pre-push reports live OpenSpec spec files as not formatted
- WHEN the drift is repaired
- THEN maintainers MUST run `di-effect docs format markdown` on the reported spec files
- AND the repair MUST NOT use raw `mdformat` or hand-edit Markdown spacing to bypass repository
  formatter semantics

### Requirement: Freshness Archive Governance

The system MUST evaluate documentation freshness against configured active document classes while
excluding historical archive records from active freshness findings.

#### Scenario: active docs are checked against configured freshness classes

- GIVEN `.config/tooling/docs/governance.toml` declares document classes with path patterns,
  metadata fields, and max-age budgets
- WHEN `di-effect docs check quality doc-freshness` scans active Markdown documents
- THEN matching documents MUST be checked for the configured metadata field
- AND missing required metadata or dates older than the configured budget MUST be reported

#### Scenario: historical docs do not create active freshness findings

- GIVEN a Markdown document lives under an `archive` path segment or declares `Status` as
  `Archived`, `Superseded`, or `Deprecated`
- WHEN the freshness runtime scans that document
- THEN the document MUST be treated as historical
- AND it MUST NOT emit an active freshness finding

#### Scenario: archive candidates are machine-readable

- GIVEN active freshness findings exist
- WHEN the freshness runtime runs with archive proposal output enabled
- THEN it MUST write a JSON archive-candidate report with selected count, candidate count, stale
  count, missing metadata count, and candidate rows

#### Scenario: planning archive queue gates current planning surfaces

- GIVEN planning archive candidate queue governance is checked
- WHEN `di-effect docs sync archive-candidate-queue` runs
- THEN it MUST validate the current planning index mapping and topic metadata
- AND it MUST run docs and policy gates before reporting the queue as pass

### Requirement: Remote Changed-Scope Docs Format Covers Live And Archived OpenSpec Markdown

Remote changed-scope docs proof MUST enforce the repository markdown formatter across live OpenSpec
specs and archived OpenSpec change documents that appear in the pushed branch delta.

#### Scenario: pushed branch delta includes archived OpenSpec markdown

- GIVEN a pushed branch delta includes live OpenSpec specs or archived OpenSpec change documents
- WHEN remote docs checks run markdown format validation
- THEN each changed OpenSpec markdown file MUST match `di-effect docs format markdown` output
- AND formatter drift MUST fail with the concrete path before the pipeline can pass.

### Requirement: Active Examples Governance Docs Use Stable Role Filenames

Active examples governance documents MUST use stable role-based filenames instead of temporal state
labels.

#### Scenario: examples governance document avoids temporal state filename

- GIVEN an active examples document owns catalog authority, closed issues, or follow-up governance
- WHEN semantic naming evaluates repository filenames
- THEN the document filename MUST describe the durable role it owns
- AND temporal tokens such as `current` MUST NOT appear in the active filename.

### Requirement: DocOS Registry Preserves Subject Authority Metadata

The DocOS registry MUST preserve optional subject-authority relation metadata as registry-owned
document metadata, and generated discovery artifacts MUST treat those fields as projections rather
than independent authority.

#### Scenario: registry sync preserves relation metadata

- GIVEN a document row in `docs/_meta/registry.toml` declares non-empty `subject`, `canonical_for`,
  `derived_from`, `supersedes`, `superseded_by`, or `evidence_refs` fields
- WHEN DocOS registry synchronization reconciles current Markdown files with existing registry rows
- THEN the synchronized row MUST preserve those non-empty relation fields
- AND absent or empty optional relation fields MAY be omitted from the synchronized row

#### Scenario: registry sync merges relation metadata into document rows

- GIVEN an existing registry row contains relation metadata and base document fields
- WHEN DocOS registry synchronization builds the emitted document row from filesystem inventory
- THEN preserved relation metadata MUST be merged into the same row as base fields such as `doc_id`,
  `path`, `type`, `owner`, `review_after`, and `notes`
- AND the merge MUST remain compatible with static validation of document row mappings

#### Scenario: registry rendering keeps relation fields optional

- GIVEN a synchronized registry document row contains optional relation list fields
- WHEN the registry TOML renderer emits `docs/_meta/registry.toml`
- THEN list relation fields MUST be rendered as TOML arrays
- AND absent or empty optional relation fields MUST NOT be emitted as empty string fields

#### Scenario: registry rendering remains formatter-stable

- GIVEN a synchronized registry document row contains a relation list whose one-line TOML assignment
  exceeds the tracked TOML column width
- WHEN the registry TOML renderer emits `docs/_meta/registry.toml`
- THEN the relation list MUST be rendered as a multiline TOML array compatible with the tracked TOML
  formatter
- AND `di-effect docs sync registry --check` MUST agree with the formatted tracked registry output

#### Scenario: generated artifacts project registry relation metadata

- GIVEN a registry document row includes subject-authority relation fields
- WHEN DocOS catalog or machine-doc manifest artifacts are generated
- THEN the generated entry SHOULD include those relation fields for discovery
- AND the generated artifact MUST remain a derived view of the registry rather than a new source of
  truth

### Requirement: DocOS Fact Ledger Projects Registry Truth

DocOS artifact generation MUST provide a generated fact ledger that projects registry-owned document
facts for cleanup and governance review without becoming a second source of truth.

#### Scenario: fact ledger records document facts

- GIVEN `docs/_meta/registry.toml` contains governed document rows
- WHEN DocOS artifact generation runs
- THEN `docs/_meta/fact_ledger.json` MUST include one entry per registry document
- AND each entry MUST include existence and core registry metadata needed for documentation cleanup

#### Scenario: fact ledger records relation candidates

- GIVEN registry document rows declare optional path-like relation metadata
- WHEN the fact ledger is generated
- THEN the ledger MUST expose relation edges with target registration and existence facts
- AND duplicate canonical subject ownership and broken relation targets MAY appear as issue
  candidates

#### Scenario: generated fact ledger remains derived

- GIVEN consumers inspect `docs/_meta/fact_ledger.json`
- WHEN they need authoritative document identity or relation metadata
- THEN they MUST treat `docs/_meta/registry.toml` as the source of truth
- AND the fact ledger MUST be regenerated through DocOS artifact control rather than edited by hand

### Requirement: DocOS Relation Integrity Gate

DocOS governance MUST provide a relation-integrity check that validates registry-owned
subject-authority metadata before documentation cleanup depends on it.

#### Scenario: canonical subject ownership stays singular

- GIVEN registry rows declare `canonical_for` values
- WHEN relation integrity runs
- THEN each canonical subject MUST have at most one active canonical owner
- AND archived, deprecated, superseded, derived, or historical rows MUST NOT declare canonical
  ownership

#### Scenario: path-like relation targets resolve

- GIVEN registry rows declare `derived_from`, `supersedes`, `superseded_by`, or `evidence_refs`
- WHEN relation integrity runs
- THEN every path-like target MUST resolve to a registered registry row
- AND every registered target MUST exist on disk

#### Scenario: supersession edges are symmetric

- GIVEN a registry row declares `supersedes` or `superseded_by`
- WHEN relation integrity runs
- THEN the paired target row MUST declare the inverse relation

### Requirement: Planning Sediment Belongs To Owning Domains

Active governed planning material MUST move to the narrowest owning documentation domain once its
current role is known, while `docs/planning/` preserves historical planning evidence and transition
routing.

#### Scenario: active execution contracts do not remain under planning

- GIVEN a governed document can guide current operational execution
- WHEN it is no longer a rough planning packet
- THEN it MUST live under the owning operations or reference domain
- AND `docs/planning/` MUST link to that authority instead of preserving a duplicate live authority

#### Scenario: historical planning packets remain discoverable

- GIVEN a planning document is retained for traceability only
- WHEN registry and navigation surfaces describe it
- THEN its state MUST be historical or archived
- AND the planning index MUST present it as evidence rather than current action authority

### Requirement: Navigation Views Progressively Disclose Authority

Active navigation pages MUST remain derived reader views and MUST route readers from role or task to
the owning authority before exposing broad indexes.

#### Scenario: navigation is not duplicate authority

- GIVEN a portal, zone, or site-index page describes where to read next
- WHEN registry metadata classifies that page
- THEN the page MUST NOT claim canonical authority for the linked subjects
- AND it MUST identify the owner surfaces that carry current truth

#### Scenario: readers can expand from task to deep index

- GIVEN a reader enters through the docs root, Sphinx index, portal, or zone map
- WHEN the reader follows a role or task path
- THEN the path SHOULD name the immediate owner surface first
- AND broad generated or archival indexes SHOULD appear only after the owner path is clear

### Requirement: Examples Catalog Projections Stay Auto-Block Governed

Examples catalog projection blocks MUST be governed by `di-effect docs auto-blocks` and rendered
from the canonical examples catalog projection helpers.

#### Scenario: examples catalog projections refresh from catalog renderers

- GIVEN `examples/index.md` contains the `examples_public_catalog` generated block
- AND `examples/README.md` contains the `examples_proof_matrix` generated block
- WHEN `di-effect docs auto-blocks` runs
- THEN both blocks MUST be rendered from `EXAMPLE_CATALOG` through
  `di_effect_tooling.workflow.execution.example_docs`
- AND `di-effect docs auto-blocks --check` MUST report drift when either block diverges from that
  rendered output

#### Scenario: existing examples auto-block markers remain stable

- GIVEN an examples document uses `<!-- DOC-AUTO: <id>:start -->` as its generated block start
  marker
- WHEN `di-effect docs auto-blocks` refreshes that block
- THEN the refresh MUST preserve the existing marker spelling
- AND other auto-block documents MAY continue using `<!-- DOC-AUTO: <id> -->`

### Requirement: Docs Root Entry Contract Stays Kernel-First

The docs root README MUST expose the entry section declared by the root guidance contract.

#### Scenario: docs root README exposes kernel-first entry heading

- GIVEN `docs/_meta/contracts.toml` declares the `docs-root-readme-structure` contract
- WHEN the root guidance document contract test evaluates `docs/README.md`
- THEN `docs/README.md` MUST expose `Kernel-First Entry`
- AND the document MUST NOT rely on the retired `Start Here` heading to satisfy that entry role

### Requirement: Post-Policy DocOS Artifact Repairs Use Artifact Control

Generated DocOS metadata repairs discovered during strict publication proof MUST refresh through the
DocOS artifact control command.

#### Scenario: stale control artifacts refresh through artifact control

- GIVEN full policy reports `docs/_meta/catalog.json` or `docs/_meta/fact_ledger.json` as stale
- WHEN maintainers repair the generated artifact drift
- THEN they MUST run `di-effect docs artifacts control`
- AND `di-effect docs artifacts control --check` MUST pass before publication resumes

### Requirement: DocOS Relation Integrity Runs In Routine Gates

DocOS relation integrity MUST participate in routine documentation validation paths that can change
or depend on registry subject-authority metadata.

#### Scenario: fast docs checks include relation integrity

- GIVEN changed documentation paths trigger DocOS registry sync during `di-effect docs check fast`
- WHEN the fast docs check executes DocOS preflight steps
- THEN it MUST run relation integrity after registry sync
- AND it MUST run relation integrity before DocOS artifact freshness checks

#### Scenario: docs policy includes relation integrity

- GIVEN repository policy builds documentation governance steps
- WHEN the docs policy catalog is assembled
- THEN it MUST include relation integrity alongside registry validation
- AND relation integrity MUST call the canonical
  `di-effect docs check governance relation-integrity` surface

#### Scenario: docs policy includes source-boundary integrity

- GIVEN repository policy builds documentation governance steps
- WHEN the docs policy catalog is assembled
- THEN it MUST include docs source-boundary integrity alongside relation integrity
- AND source-boundary integrity MUST call the canonical
  `di-effect docs check governance structure-boundaries` surface

#### Scenario: registry edits trigger relation integrity before commit

- GIVEN a local commit changes registry relation truth or the relation-integrity runtime
- WHEN pre-commit evaluates documentation governance hooks
- THEN it MUST run the canonical relation-integrity command before the commit is accepted

### Requirement: DocOS Registry IDs Stay Unique Across Concurrent Planning Moves

DocOS registry IDs MUST remain unique when concurrent documentation phases add new records in the
same domain.

#### Scenario: operations document IDs do not collide after rebases

- GIVEN operations blueprint documents and migrated operations documents are both registered
- WHEN registry validation checks document identity
- THEN every `DOC-OPS-*` ID MUST identify exactly one registry row
- AND generated DocOS catalog and fact ledger projections MUST reflect the repaired IDs

#### Scenario: guide document IDs do not collide after rebases

- GIVEN guide runbooks and guide reference matrices are both registered
- WHEN registry validation checks document identity
- THEN every `DOC-GUIDE-*` ID MUST identify exactly one registry row
- AND generated DocOS catalog and fact ledger projections MUST reflect the repaired IDs

### Requirement: DocOS Constitutional Model Uses Existing Authority Surfaces

DocOS MUST define its knowledge-sedimentation model, audience model, entity budget, and
SSOT/MECE/DRY tests through existing canonical documentation authority rather than a parallel
charter surface.

#### Scenario: operating model states first principles

- GIVEN a maintainer needs to understand what DocOS means
- WHEN they read the reusable documentation operating model
- THEN the model MUST define DocOS as knowledge sedimentation rather than directory cleanup
- AND it MUST define the audience model, sedimentation loop, entity budget, and SSOT/MECE/DRY tests

#### Scenario: repository adoption binds the model locally

- GIVEN the repository applies the reusable DocOS model
- WHEN maintainers read the repository documentation adoption contract
- THEN the contract MUST identify the canonical DocOS authority set
- AND it MUST forbid new DocOS entities unless existing metadata, relation, generated-view, or
  OpenSpec state cannot express the distinction without ambiguity

### Requirement: DocOS Semantic Audits Remain Evidence Until Promoted

DocOS semantic audits MUST record archive, freshness, uniqueness, registry, and relation facts as
evidence snapshots unless a subsequent governed change promotes repeatable audit generation or
blocking policy.

#### Scenario: semantic audit records current cleanup candidates

- GIVEN maintainers need a full DocOS semantic baseline before cleanup
- WHEN they create a semantic audit dossier
- THEN the dossier MUST identify archive candidates, freshness findings, uniqueness findings,
  registry identity state, and relation-integrity state
- AND it MUST distinguish immediate cleanup candidates from future automation or policy candidates

#### Scenario: semantic audit does not become authority

- GIVEN a semantic audit dossier records current findings
- WHEN it disagrees with the registry, fact ledger, live specs, ADR/DEC, or operations authority
- THEN those canonical surfaces MUST remain authoritative
- AND the audit dossier MUST be treated as evidence to refresh or promote through a subsequent
  governed transition

### Requirement: DocOS Navigation Views Route To Owner Authority

DocOS navigation views MUST route readers through owner authority surfaces before evidence or
generated views when the reader needs current truth.

#### Scenario: portal exposes authority ladder

- GIVEN a reader enters through the documentation portal
- WHEN more than one document appears relevant
- THEN the portal MUST distinguish source judgment, change authority, use authority, evidence, and
  derived views
- AND it MUST state that derived views route to owners rather than own facts

#### Scenario: zones separate storage from authority

- GIVEN a reader enters through the zone map
- WHEN they inspect a physical documentation zone
- THEN the zone page MUST explain that zones are storage and governance boundaries
- AND it MUST tell readers how each zone promotes, repairs, or routes authority

### Requirement: DocOS Semantic Audit Is Repeatable Derived Governance

DocOS semantic audit evidence MUST be reproducible through a governance command that composes
existing registry, fact-ledger, freshness, uniqueness, and relation facts without becoming a new
authority.

#### Scenario: semantic audit report reuses fact owners

- GIVEN a maintainer needs the current DocOS cleanup state
- WHEN `di-effect docs check governance semantic-audit` runs
- THEN it MUST derive registry identity facts from the registry/catalog owner
- AND it MUST derive relation findings from relation-integrity and fact-ledger owners
- AND it MUST derive archive-candidate facts from the existing freshness runtime
- AND it MUST emit a derived report that names those owner surfaces

#### Scenario: semantic audit check fails on actionable findings

- GIVEN the semantic audit detects missing documents, relation violations, duplicate identity, or
  freshness candidates
- WHEN the command completes
- THEN it MUST return a failing check result
- AND it MUST preserve the source finding category so the maintainer can route repair to the owning
  surface

#### Scenario: semantic audit rejects derived source-of-truth claims

- GIVEN a DocOS registry row is a generated view or declares `authority = "derived"`
- AND the same row declares `source_of_truth = true`
- WHEN `di-effect docs check governance semantic-audit` runs
- THEN the check MUST fail with the registry path and the contradictory source-of-truth claim
- AND maintainers MUST repair the row by moving current authority to an owner surface or marking the
  generated/derived row as non-authoritative

### Requirement: DocOS Batch Closeout Regenerates Control Artifacts

DocOS batch closeout MUST regenerate and validate tracked control-plane artifacts after local
task-branch replay so machine projections remain consistent with the current documentation graph.

#### Scenario: final closeout syncs derived metadata

- GIVEN a DocOS batch has replayed one or more local task branches onto `dev`
- WHEN final integration acceptance runs
- THEN maintainers MUST run the existing DocOS artifact owner to regenerate tracked control
  artifacts
- AND they MUST validate those artifacts with the corresponding check command
- AND they MUST NOT hand-edit generated artifact payloads as source-of-truth content

### Requirement: Docs Physical Layout Uses Storage Boundaries

Governed docs layout MUST avoid encoding parallel semantic views as independent authored top-level
directories when an existing storage boundary or generated portal view already owns the role.

#### Scenario: onboarding lives under guides

- GIVEN onboarding documents are governed procedural guide surfaces
- WHEN maintainers organize the docs physical tree
- THEN onboarding documents MUST live under `docs/guides/onboarding/`
- AND `docs/onboarding/` MUST NOT remain an authored top-level docs root
- AND moved onboarding paths MUST have redirect metadata or stable-path handling when required

#### Scenario: zone maps are portal or generated views

- GIVEN zone navigation is a derived view over DocOS control-plane metadata
- WHEN maintainers organize the docs physical tree
- THEN zone-map content MUST live in `docs/portal/` or generated docs artifacts
- AND `docs/zones/` MUST NOT remain an authored top-level docs root
- AND the zone view MUST NOT become a second authority over registry, taxonomy, or stable paths

### Requirement: DocOS Fact Ledger Publishes Subject Closures

The generated DocOS fact ledger MUST expose subject closure rows derived from existing control
inputs instead of requiring agents to infer authority by prose search or a parallel ledger file.

#### Scenario: subject closures derive from existing inputs

- GIVEN registry entries, stable paths, OpenSpec capabilities, and registered machine documents
  exist
- WHEN DocOS artifacts are generated
- THEN `docs/_meta/fact_ledger.json` MUST include `subject_closures`
- AND each closure SHOULD include owner, authority, contract, proof, human, agent, machine, derived,
  chronicle, and gap fields when known
- AND missing fields MUST be reported in `gaps` rather than guessed
- AND no separate `subject_ledger.json` source or generated artifact is required

### Requirement: Docs Artifact Topology Keeps One Runtime Owner

Docs site builds MUST keep authored docs, tracked generated docs views, and runtime docs artifacts
physically distinct.

#### Scenario: default docs build removes stale runtime pages

- GIVEN `di-effect docs build` writes to a path under `var/artifacts/docs/`
- AND that output directory contains files from a document that no longer exists under `docs/`
- WHEN the docs build runs
- THEN the output directory MUST be cleaned before Sphinx materializes the site
- AND the removed document MUST NOT survive in `var/artifacts/docs/html/`

#### Scenario: docs source tree does not contain output roots or empty config shells

- GIVEN local or tracked paths named `docs/_build`, `docs/_static`, or `docs/_templates` exist
  without explicit content authority
- WHEN artifact hygiene validates repository residue
- THEN those paths MUST be reported as docs artifact topology residue
- AND tracked `.gitkeep` or equivalent placeholders MUST NOT be used to preserve empty docs
  directories

#### Scenario: tracked generated views remain distinct from runtime copies

- GIVEN `docs/_generated` contains tracked generated documentation views
- AND Sphinx emits copied/generated site files under `var/artifacts/docs/html/`
- WHEN docs build or docs artifact checks evaluate those paths
- THEN `docs/_generated` MUST remain the reviewable generated-view surface
- AND `var/artifacts/docs/html/` MUST remain untracked runtime output refreshed by clean builds

### Requirement: Sphinx Mermaid Diagrams Publish As Static Site Artifacts

Sphinx documentation builds MUST render Mermaid diagrams into static site artifacts instead of
requiring browser-side Mermaid hydration for published HTML correctness.

#### Scenario: Mermaid diagrams render as SVG objects

- GIVEN a governed Markdown document contains a Mermaid diagram
- WHEN `di-effect docs build` materializes the Sphinx HTML site under `var/artifacts/docs/html/`
- THEN the generated HTML page MUST reference a generated `mermaid-*.svg` artifact
- AND the page MUST NOT require a CDN Mermaid script or raw `<pre class="mermaid">` block for the
  diagram to render

#### Scenario: Policy validates published Mermaid artifacts

- GIVEN the full or scheduled repository policy evaluates documentation gates
- WHEN Sphinx HTML output has been materialized under `var/artifacts/docs/html/`
- THEN the policy catalog MUST include `di-effect docs check quality sphinx-mermaid-artifacts`
- AND that check MUST fail when published HTML lacks `mermaid-*.svg` references or leaks raw Mermaid
  runtime markup

#### Scenario: Mermaid command selection stays repo-configured

- GIVEN Sphinx initializes the tracked docs configuration
- WHEN Mermaid rendering is configured
- THEN the command MUST prefer `DI_EFFECT_DOCS_MERMAID_CMD` when set
- AND it MUST otherwise use an available `mmdc` executable or the repository-defined `npx` Mermaid
  CLI fallback
- AND Mermaid config and Puppeteer config paths MUST resolve from tracked repository configuration

### Requirement: Planning Archive Uses Registered Series Directories

Planning archive evidence MUST group historical packet families under registered series directories
below `docs/planning/archive/` while preserving registered series filenames inside each family.

#### Scenario: archived planning packet filenames encode series and ordinal

- GIVEN a retained historical planning document belongs to a known planning packet family
- WHEN document naming and DocOS registry synchronization evaluate that file
- THEN the path MUST use the `docs/planning/archive/<series-directory>/<series-ordinal-slug>.md`
  shape
- AND the series directory MUST identify the historical planning packet family
- AND the filename MUST retain the registered `series-ordinal-slug.md` identity
- AND direct flat files MUST NOT remain under `docs/planning/archive/`

#### Scenario: historical planning archive renames preserve identity through redirects

- GIVEN a historical planning archive document path is moved into a registered series directory
- WHEN DocOS registry and semantic-link normalization process the current docs tree
- THEN the old path MUST be represented through `docs/_meta/redirects.toml` when compatibility is
  required
- AND generated registry, catalog, fact ledger, toctree, and semantic links MUST point to the
  canonical nested path

### Requirement: Docs Knowledge Sedimentation Is Relation-First

Governed documentation MUST route rough knowledge, current authority, derived views, and historical
evidence through declared document relations instead of creating parallel authority surfaces.

#### Scenario: rough knowledge moves by owner relation

- GIVEN a candidate idea, plan, study, or generated finding becomes necessary for current action
- WHEN maintainers promote that knowledge
- THEN the promoted wording MUST move to the narrowest owning surface such as OpenSpec, ADR, DEC,
  guide, operation, package README, or registry
- AND the original rough or historical surface MUST remain evidence, archive, or derivation rather
  than a second current authority

#### Scenario: navigation expands progressively

- GIVEN a reader starts from the docs index or portal
- WHEN the reader needs more detail
- THEN the navigation surface MUST route from role or task entrypoints to the owning authority chain
- AND generated reports, planning archives, studies, and API references MUST be presented as
  derived, historical, exploratory, or reference surfaces according to their actual role

### Requirement: Generated And API Surfaces Stay Non-Canonical Unless They Own The Subject

Generated documentation projections and API reference stubs MUST declare their boundary to avoid
being mistaken for source truth.

#### Scenario: generated docs are tracked projections

- GIVEN a document lives under `docs/_generated/`
- WHEN humans or agents read it
- THEN it MUST be treated as a derived projection over source records, registries, or generated
  analysis inputs
- AND maintainers MUST repair drift by updating the owning source or generator and regenerating the
  projection
- AND maintainers MUST NOT hand-author source authority inside `docs/_generated/`

#### Scenario: API docs are authored Sphinx reference stubs

- GIVEN a document lives under `docs/api/`
- WHEN humans or agents read it
- THEN it MUST be treated as an API reference view over package docstrings and autodoc targets
- AND behavior authority MUST remain with OpenSpec, package code, package README surfaces, and
  accepted decisions as applicable
- AND API stub changes MUST not replace required behavior, decision, or lifecycle changes

### Requirement: Docs Lifecycle Pruning Preserves Authority And Removes Dead Compatibility

Governed documentation lifecycle cleanup MUST preserve current authority and high-value evidence
while deleting low-value historical residue and stale compatibility mappings that no longer resolve
to existing owner surfaces.

#### Scenario: obsolete historical templates can be deleted

- GIVEN a historical document is archived, superseded, and only preserves an obsolete template or
  cadence artifact
- AND current authority or retained evidence already explains the replacement boundary
- WHEN maintainers run a docs lifecycle cleanup
- THEN the obsolete template MAY be deleted instead of retained as another archive page
- AND active navigation MUST route to the current authority or retained evidence owner

#### Scenario: redirect rows must resolve to existing authority or evidence

- GIVEN `docs/_meta/redirects.toml` contains a compatibility mapping
- WHEN the redirect target no longer exists in the governed docs tree
- THEN maintainers MUST either retarget the row to an existing owner surface or remove the row
- AND redirect metadata MUST NOT preserve compatibility for retired corpora whose archive policy
  declares git history as the recovery path

#### Scenario: redirect metadata remains compatibility authority

- GIVEN docs registry synchronization, semantic link normalization, or docs governance checks need
  historical path compatibility
- WHEN maintainers evaluate whether `docs/_meta/redirects.toml` is still needed
- THEN they MUST treat the file as a current compatibility metadata surface
- AND they MUST prune stale rows instead of deleting the redirect mechanism unless all consuming
  checks and specifications are removed in the same governed change

### Requirement: Archived Planning Micro-Fragments May Compress Into Evidence Ledgers

Archived planning packet compression MUST preserve evidence, redirectability, and current authority
boundaries. Packet families MAY compress small historical fragment files into one retained evidence
ledger.

#### Scenario: archived micro-fragments compress without becoming current authority

- GIVEN archived planning documents are small chapter fragments of one retained historical packet
- AND their content can be preserved under stable sections in one archive ledger
- WHEN maintainers prune the packet family
- THEN the original micro-fragment files MAY be deleted
- AND the retained ledger MUST remain archival evidence rather than current authority
- AND active docs MUST route current behavior or decisions to OpenSpec, ADR/DEC, guides, operations,
  package docs, or other owning surfaces

#### Scenario: old fragment paths remain redirectable

- GIVEN an archived planning micro-fragment file is deleted after compression
- WHEN historical links or semantic-link normalization resolve the old path
- THEN `docs/_meta/redirects.toml` MUST map the old path to the retained ledger or a narrower ledger
  section
- AND generated registry, catalog, fact ledger, and toctree projections MUST point at existing
  current paths

### Requirement: DocOS Rebalance Findings Close Through Owner-Led Disposition

DocOS rebalance governance MUST classify structural findings by owner-led disposition before
maintainers split, merge, delete, or exempt documentation surfaces.

#### Scenario: archive micro-fragments close through evidence compression

- GIVEN a rebalance finding names archived planning documents that are small fragments of one
  historical packet
- WHEN maintainers close the finding
- THEN they MUST either merge the fragments into a retained archive ledger with redirects or record
  why the fragment remains independently useful evidence

#### Scenario: generated projection size closes through generator ownership

- GIVEN a rebalance finding names a document under `docs/_generated/`
- WHEN maintainers close the finding
- THEN they MUST change the generator, source metadata, or tracked projection policy
- AND they MUST NOT hand-author the generated document as source truth

#### Scenario: active authority splits preserve owners

- GIVEN a rebalance finding names an active authority document
- WHEN maintainers split or route the document
- THEN each extracted section MUST move to the narrowest owning surface
- AND the original surface MUST remain a landing, summary, retained authority, or redirectable
  evidence surface rather than a duplicated authority

#### Scenario: non-actionable storage findings are explicit

- GIVEN a rebalance finding is caused by an intentional storage boundary such as decision-series
  identity, a canonical docs section root, or a generated projection view
- WHEN maintainers decide not to change physical files
- THEN the disposition MUST be tracked in docs rebalance policy or documentation debt evidence
- AND future rebalance output MUST distinguish the justified exception from actionable findings

#### Scenario: final docs batch closeout is reproducible

- GIVEN a docs-system rebalance batch changes authored docs, generated projections, redirects, or
  lifecycle policy
- WHEN maintainers close out the batch
- THEN they MUST regenerate registry, catalog, fact ledger, toctree, ontology, and quality inventory
  projections
- AND they MUST validate docs, OpenSpec, generated artifacts, and policy gates before task closeout

### Requirement: Docs Source Structure Boundaries Stay Executable

Documentation source governance MUST keep authored docs, tracked reviewable projections, runtime
outputs, planning archive records, and canonical proof-entry guidance in one enforceable boundary
without adding parallel documentation topology authorities.

#### Scenario: empty documentation output roots fail structure validation

- GIVEN an empty output root such as `docs/_build/` exists under the docs source tree
- WHEN `di-effect docs check governance structure-boundaries` validates the repository
- THEN the check MUST fail even if that output root contains no files
- AND the diagnostic MUST direct documentation runtime artifacts to `var/artifacts/docs/`

#### Scenario: planning archive records keep sequence-prefixed filenames

- GIVEN a retained planning archive record lives below `docs/planning/archive/<series>/`
- WHEN `di-effect docs check governance structure-boundaries` validates the repository
- THEN the filename MUST use `<prefix>-<nnn>-<slug>.md`
- AND the prefix MUST be lowercase
- AND the sequence MUST be three digits
- AND direct files under `docs/planning/archive/` MUST remain invalid

#### Scenario: docs policy gates include structure-boundary validation

- GIVEN docs changes trigger the policy catalog
- WHEN `di-effect policy run --mode fast --working-tree-scope` evaluates docs steps
- THEN the docs structure-boundary check MUST be selected for docs-scoped changes
- AND its mode declaration MUST keep the gate available to fast, local, full, and scheduled policy
  modes without duplicating the mode list in parallel code

#### Scenario: onboarding test proof uses the repository command plane

- GIVEN onboarding guidance describes local Python proof
- WHEN it explains how to respond to repo-root `uv run pytest` failures
- THEN the guidance MUST treat that command as invalid root-surface evidence
- AND it MUST route focused, fast, and broad Python proof through `di-effect test run`

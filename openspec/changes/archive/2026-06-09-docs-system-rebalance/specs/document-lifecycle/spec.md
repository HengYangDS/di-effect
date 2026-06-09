# Delta for document-lifecycle

---

## ADDED Requirements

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

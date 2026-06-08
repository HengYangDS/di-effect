---
Status: Active
Date: 2026-05-12
---

# Decision Record Operating Model

- **Status**: Active
- **Last Updated**: 2026-05-14
- **Scope**: ADR and DEC lifecycle, versioning, authority, and quality gates
- **Owner**: Architecture Committee
- **Reference map**: [Reference Guides Index](README.md)

This guide is the operating contract for repository decision records. It defines the shared system
behind Architecture Decision Records (ADR) and tooling/process Decision Records (DEC), while keeping
their authority boundaries separate.

---

## Purpose

Decision records exist to preserve durable judgment. They do not replace specifications, runbooks,
generated registries, or code. A good decision record answers four questions with no ambiguity:

1. **Position**: which authority surface owns this subject?
1. **Meaning**: what ruling constrains future work?
1. **Role**: which downstream specs, code, tools, or processes must obey it?
1. **Evidence**: why is this ruling still credible?

ADR and DEC share one record mechanism because they both preserve decisions. They differ only in
subject ownership: ADR governs architecture, while DEC governs process and tooling authority.

---

## Authority Model

Decision records are durable rulings, not current behavior specifications.

| Surface          | Owns                                                                    | Does Not Own                                     |
| ---------------- | ----------------------------------------------------------------------- | ------------------------------------------------ |
| Tao              | Judgment, compression, boundary, and evidence interpretation            | Concrete implementation paths                    |
| ADR              | Architecture invariants, runtime semantics, package ontology, contracts | Tool workflow, collaboration mechanics, runbooks |
| DEC              | Tooling, process, projection, collaboration, command-plane choices      | Kernel architecture or live behavior contracts   |
| OpenSpec spec    | Current behavior requirements and scenarios                             | Historical decision rationale                    |
| Guide / runbook  | How to use, operate, or execute                                         | Durable authority unless backed by ADR/DEC/spec  |
| Registry / index | Derived navigation and inventory                                        | New truth not present in source decision records |

When two surfaces appear to conflict, use the smallest authoritative surface that owns the subject.
If the subject is behavior, update OpenSpec. If it is architecture, update ADR. If it is tooling or
process, update DEC. If it is only usage, update a guide or runbook.

---

## Record Kinds

### ADR

Use an ADR when a change modifies or establishes:

- kernel semantics, runtime contracts, type or error boundaries;
- package topology, package ontology, or canonical host ownership;
- architecture-level extension contracts, portability boundaries, or invariants;
- repository-system architecture that constrains implementation choices.

### DEC

Use a DEC when a change modifies or establishes:

- tooling selection, command-plane policy, collaboration model, or projection mechanics;
- documentation, registry, OpenSpec, worktree, CI, or agent workflow policy;
- operational authority that is durable but not a kernel/runtime architecture decision.

---

## Family Surfaces

ADR and DEC use the same family layout. The family README is a landing and operating guide; it is
not the generated primary-record list.

| Surface             | ADR                                           | DEC                                           | Role                                            |
| ------------------- | --------------------------------------------- | --------------------------------------------- | ----------------------------------------------- |
| Landing guide       | `docs/decisions/adr/README.md`                | `docs/decisions/dec/README.md`                | Boundary, author workflow, and artifact links   |
| Record index        | `docs/decisions/adr/adr-index.md`             | `docs/decisions/dec/dec-index.md`             | Generated record list plus reading-order SSOT   |
| Dependency map      | `docs/decisions/adr/adr-dependency-map.md`    | `docs/decisions/dec/dec-dependency-map.md`    | Decision-to-decision reference map              |
| Implementation link | `docs/decisions/adr/adr-code-links.md`        | `docs/decisions/dec/dec-code-links.md`        | Authored forward links plus derived reverse map |
| Knowledge graph     | `docs/_generated/decision-graph.md`           | `docs/_generated/decision-graph.md`           | Generated cross-family trace graph              |
| Changelog           | `docs/_generated/decision-changelog.md`       | `docs/_generated/decision-changelog.md`       | Generated ledger-event stream                   |
| Coverage matrix     | `docs/_generated/decision-coverage-matrix.md` | `docs/_generated/decision-coverage-matrix.md` | Generated evidence, impact, and graph coverage  |
| Family registry     | `docs/_meta/decision_families.toml`           | `docs/_meta/decision_families.toml`           | Machine-readable family contract                |
| Record manifest     | `docs/_meta/decision_record_manifest.json`    | `docs/_meta/decision_record_manifest.json`    | Generated machine projection                    |
| Template            | `docs/decisions/adr/templates/`               | `docs/decisions/dec/templates/`               | Starting shape for new primary records          |

Generated family summaries are synchronized into the README files, but generated primary-record
tables stay in the record-index files. The generated knowledge graph is a derived cross-family
projection, not a new authority surface; it includes authority, package, process-surface,
supersession, and edge-impact review lenses so reviewers do not have to infer those views from the
raw edge table. The generated decision changelog is likewise derived: it gathers primary-record
ledger rows into one cross-family event stream with typed evidence and impact categories, but the
primary ADR/DEC ledger row remains the authority. The generated coverage matrix joins ledger
classes, evidence types, impact categories, and graph edge types so closeout can see coverage gaps
without scraping every record. A record family is out of sync when its README, record index,
dependency map, implementation link registry, knowledge graph, changelog, coverage matrix,
decision-family registry, machine manifest, DocOS registry, and generated artifacts disagree about
the active record set or authority boundary. The governed family contract is checked by
`di-effect docs check quality decision-family-symmetry`.

Operational reports are command surfaces, not new document truth. `di-effect docs decision report`
summarizes closeout readiness from primary records, ledger-event counts, generated-artifact drift,
graph edges, and the required ADR/DEC gate bundle. `di-effect docs decision trace` queries the
derived graph by decision record, package bucket, command, OpenSpec capability, process surface,
edge type, or target substring and includes edge-impact text so reviewers can inspect the same
lenses without hand-parsing `docs/_generated/decision-graph.md`.
`di-effect docs decision staleness`, `di-effect docs decision drift`,
`di-effect docs decision spot-check`, and `di-effect docs decision evidence-bundle` are
post-closeout review surfaces for semantic aging, changed-target review, high-authority sample
review, and local evidence capture. `di-effect docs check quality decision-conflicts` is the
blocking structural conflict detector for status, latest ledger class, path placement, duplicate
primary IDs, and supersession contradictions. Read-model commands support `--report-json` when a
machine consumer needs schema-versioned evidence without scraping terminal output. The policy docs
slice persists staleness, drift, and spot-check evidence under `var/reports/governance/` during
docs-focused runs, and the review report payloads are validated against tracked report schemas
before they are written.

`docs/_meta/decision_families.toml` is the machine source for family roots, template paths, metadata
order, authority terms, forbidden fields, and cross-family reference roles. The generated
`docs/_meta/decision_record_manifest.json` projects that registry plus primary record metadata for
tools; it is tracked as a reviewable generated contract even though disposable generated JSON
remains ignored by default. Tooling fails closed when the family registry is missing instead of
reconstructing ADR/DEC contracts from private fallback constants. The schema files
`resources/schema/docos/decision-family-registry.schema.json` and
`resources/schema/docos/decision-record-manifest.schema.json` declare the machine contract shape for
those tracked decision governance artifacts; `di-effect docs check quality decision-artifacts`
validates both the family registry and the generated manifest against those contracts. The optional
review report schemas under the same schema root validate staleness, drift, and spot-check JSON
evidence before policy can persist it.

---

## Lifecycle

| Status     | Directory        | Meaning                                               | Rules                                   |
| ---------- | ---------------- | ----------------------------------------------------- | --------------------------------------- |
| Draft      | `templates/`     | Starting point or unaccepted proposal shape           | Not normative                           |
| Accepted   | `accepted/`      | Active decision                                       | Appears in active reading order         |
| Superseded | `archive/`       | Historical record replaced by another decision        | Must declare a valid superseding record |
| Archived   | archive-only use | Historical non-decision material, not primary ADR/DEC | Not used for primary ADR/DEC files      |

Accepted records must not live under `archive/`. Superseded primary records must not live under
`accepted/`. Supersession is a graph edge, not a prose-only note.

---

## Version Semantics

Decision records carry two clocks and one ledger. They must not collapse these concepts.

| Field                  | Meaning                                       | Update When                                        |
| ---------------------- | --------------------------------------------- | -------------------------------------------------- |
| `Decision Date`        | Date the decision was first accepted          | Only when the record is created                    |
| `Decision Version`     | Latest semantic decision revision             | When the ruling or its normative rationale changes |
| `Decision Change Date` | Date of the latest semantic decision revision | Same time as `Decision Version`                    |
| `Record Review Date`   | Documentation freshness and schema review     | Editorial maintenance or decision-record migration |
| Registry `updated`     | Generated DocOS registry materialization date | Registry sync regenerates derived artifacts        |

`Latest Version`, body-level `Updated`, and body-level `Last Updated` are deprecated for primary
ADR/DEC files. They mixed semantic decision changes with document maintenance and made changelogs
look precise while staying ambiguous.

`Decision Change Ledger` is the only changelog for semantic decision authority. Its latest row must
match `Decision Version` and `Decision Change Date`.

Semantic updates normally use the next minor version. `Clarified` and `Mechanized` changes are
minor-only because they refine or enforce an existing ruling. `Amended` and `Superseded` may use a
major bump when they break or transfer authority; otherwise they also use the next minor version.
`Accepted` is reserved for the initial `1.0` row.

### Change Classes

| Class        | Meaning                                                                |
| ------------ | ---------------------------------------------------------------------- |
| `Accepted`   | Initial accepted ruling.                                               |
| `Amended`    | Normative ruling changed without replacing the decision identity.      |
| `Clarified`  | Existing ruling made more precise without expanding its authority.     |
| `Mechanized` | Enforcement, generated surfaces, or implementation evidence was added. |
| `Superseded` | Record lost current authority and now points to a replacing decision.  |

Editorial cleanup that does not change the ruling updates `Record Review Date` only. It must not
increment `Decision Version` and must not add a ledger row.

### Ledger Shape

Primary ADR/DEC records must use this table:

| Version | Date       | Change Class | Authority Delta | Impact                                       | Evidence                                                      |
| ------- | ---------- | ------------ | --------------- | -------------------------------------------- | ------------------------------------------------------------- |
| 1.0     | YYYY-MM-DD | Accepted     | Initial ruling  | Establishes initial authority for the scope. | [Authority Model](#authority-model) + [Lifecycle](#lifecycle) |

The table is newest-first. `Authority Delta` states the concrete ruling, boundary, enforcement, or
generated-artifact change. `Impact` states what downstream review, implementation, registry, or
authority surface is affected. `Evidence` points to the body section, linked spec, implementation
proof, registry, or generated artifact that supports the change. The generated
`docs/_generated/decision-changelog.md` is rendered from these rows and must not be edited by hand.
Ledger evidence is typed as body, repository, specification, proof, registry, or generated-artifact
coverage. Ledger impact is typed as authority, implementation, specification, registry, process,
review, supersession, or generated-artifact impact. The generated changelog and coverage matrix
project these types for review; they do not replace concrete ledger prose.

### Authoring Command Surface

Use the decision authoring commands instead of editing lifecycle metadata, supersession edges, or
derived artifacts by hand:

```bash
di-effect docs decision create ADR \
  --title "Title" \
  --decision-date YYYY-MM-DD \
  --review-date YYYY-MM-DD \
  --decision-makers "Architecture Committee | Repository Steward" \
  --scope "Global / Package Ontology"

di-effect docs decision create DEC \
  --title "Title" \
  --decision-date YYYY-MM-DD \
  --review-date YYYY-MM-DD \
  --decision-makers "Architecture Committee | Repository Steward" \
  --scope "Repository / Tooling Governance"
```

Use `di-effect docs decision update` for semantic decision revisions:

```bash
di-effect docs decision update ADR-041 \
  --from-version 1.2 \
  --bump minor \
  --change-date 2026-05-13 \
  --review-date 2026-05-13 \
  --change-class Mechanized \
  --authority-delta "Mechanized decision update authoring safety." \
  --impact "Binds the ruling to update-command validation and generated artifact preflight." \
  --evidence "openspec/changes/archive/2026-05-13-harden-decision-update-authoring-safety/" \
  --dry-run
```

`--from-version` is the optimistic authority guard: it must match the current `Decision Version` the
caller reviewed. `--version` may be supplied explicitly, but the command checks it against the
canonical `--bump` policy; omitting `--version` lets the command compute the next version. Run
`--dry-run` first to validate the planned transition without writing the record or refreshing
generated artifacts, then rerun without `--dry-run` after reviewing the exact record path, version
transition, impact text, and evidence.

For human-driven work, prefer the dry-run-first transaction surface:

```bash
di-effect docs decision transaction ADR-041 \
  --from-version 1.2 \
  --bump minor \
  --change-date 2026-05-14 \
  --review-date 2026-05-14 \
  --change-class Clarified \
  --authority-delta "Clarify the package authority boundary." \
  --impact "Narrows interpretation for package-boundary review without expanding authority." \
  --evidence "[Decision](#decision) + [Rationale](#rationale)"
```

`transaction` defaults to dry-run and writes only when `--apply` is present. This keeps ad hoc
authoring, AI-assisted edits, and closeout repair work on a non-mutating path until the exact diff,
typed evidence coverage, impact category, and generated artifact plan have been inspected. The
lower-level `update` command remains the canonical scripted update runtime for callers that already
choose `--dry-run` or a reviewed write path explicitly.

The semantic update command constructs the next record in memory, validates the generated ledger and
derived artifact plan, and writes the primary record plus derived decision artifacts as one local
text transaction. Dry-run emits the unified diff for the planned primary-record write, reports the
precheck summary, plans derived artifact effects, and does not write primary records or generated
artifacts. Supersede and archive use the same transaction planner: record writes, archive moves,
old-path deletes, rollback state, and derived artifact refresh are planned before any write occurs.

Use `di-effect docs decision supersede` when one accepted record replaces another. The command marks
the old record as `Superseded`, moves it to `archive/`, writes the reverse `Supersedes` edge onto
the replacement record, and refreshes generated artifacts unless disabled.

```bash
di-effect docs decision supersede ADR-041 ADR-042 \
  --from-version 1.2 \
  --version 1.3 \
  --change-date 2026-05-14 \
  --review-date 2026-05-14 \
  --authority-delta "Supersede package ontology authority with ADR-042." \
  --impact "Transfers current package-ontology authority to ADR-042." \
  --evidence "[Decision](#decision) + [Decision Change Ledger](#decision-change-ledger)" \
  --dry-run
```

Use `di-effect docs decision archive` only for a record that already declares `Status: Superseded`
and `Superseded By`. Use the refresh command when only derived ADR/DEC indexes and dependency maps
need regeneration, and use `di-effect docs decision check` for the full ADR/DEC gate bundle:

```bash
di-effect docs decision archive ADR-041
di-effect docs decision refresh
di-effect docs decision refresh --check
di-effect docs decision check
di-effect docs check quality decision-conflicts
di-effect docs decision report
di-effect docs decision report --report-json var/artifacts/docs/decision-closeout-report.json
di-effect docs decision trace --record ADR-041
di-effect docs decision trace --record ADR-041 --report-json var/artifacts/docs/decision-trace.json
di-effect docs decision trace --package packages/di-effect-tooling --edge-type implementation
di-effect docs decision trace --group-by command --limit 20
di-effect docs decision staleness --review-window-days 90
di-effect docs decision drift --base-ref origin/dev --head-ref HEAD
di-effect docs decision spot-check --report-json var/artifacts/docs/decision-spot-check.json
di-effect docs decision evidence-bundle \
  --output var/evidence/decision-record-closeout/evidence.md \
  --report-json var/artifacts/docs/decision-evidence-bundle.json
```

Refresh never changes primary record authority. It only materializes derived record indexes,
dependency maps, the cross-family decision graph, the changelog, the coverage matrix, and the
machine manifest from the current ADR/DEC primary records. Its terminal output reports whether drift
exists and which generated artifact kinds are planned.

`report` is the closeout-oriented read model: it fails when generated ADR/DEC artifacts are stale,
artifact planning reports findings, or the structural conflict detector finds contradictions, and it
lists the required quality gates that must still pass for local closure. `trace` is the graph
inspection read model: it fails on invalid filters or empty matches, can group matches by package,
command, OpenSpec capability, process surface, or record, and never edits records or generated
artifacts. `staleness` highlights records whose review date exceeds the review window, archived
OpenSpec references, and missing linked paths. `drift` maps changed implementation/spec/command
targets back to governing decisions and can fail with `--fail-on-findings` for blocking review
workflows. `spot-check` emits the position, meaning, role, mechanism, and evidence columns for an
explicit record list or for a manifest/graph-derived sample of accepted ADR and DEC records with the
highest review impact. `evidence-bundle` writes local closeout evidence under `var/evidence/`;
absolute paths and repository-local paths outside `var/evidence/` are rejected. The bundle is
evidence, not authority.

### Creation Command

Use the authoring command for initial primary-record scaffolding:

```bash
di-effect docs decision create DEC \
  --title "Worktree Lease Remediation" \
  --decision-date 2026-05-14 \
  --dry-run
```

Creation allocates or accepts a record ID, writes canonical frontmatter, creates an initial `1.0`
ledger row, reports the planned primary and derived writes during dry-run, and refreshes generated
decision artifacts unless `--no-refresh-derived` is passed.

### Diff Guard

`di-effect docs check quality decision-version-guard` compares changed ADR/DEC primary records with
the selected Git base ref. The default `AUTO` base first checks the current worktree against `HEAD`;
when the worktree has no primary-record diff, it checks the latest local commit against `HEAD^`;
otherwise it falls back to `HEAD`. This keeps the gate useful both before commit and during
post-commit closeout. It allows review-date-only refreshes, new `1.0` records, and one canonical
semantic transaction shape: body/frontmatter version clocks advance together, exactly one newest
ledger row is prepended, and all older ledger rows remain byte-for-byte intact. Arbitrary ledger
rewrites, version regressions, and split frontmatter/body clocks fail before closeout.

Ledger evidence must identify concrete support: a body section, OpenSpec change/spec, proof output,
registry artifact, or review artifact. Placeholder text such as `Decision body`, `todo`, `test`,
`unit test`, or `Automated metadata update.` is not evidence and must not enter the ledger. A single
broad body anchor such as `[Decision](#decision)`, `[Context](#context)`, `[Summary](#summary)`, or
`[Evidence](#evidence)` is under-specific; pair broad sections with the supporting context,
rationale, boundary, consequence, spec, proof, or registry artifact that makes the row auditable.
Every parsed evidence anchor or repository path must resolve, and external URLs do not satisfy
ledger evidence. Generic Authority Delta text such as `update`, `metadata update`, `doc update`,
`version bump`, or `record maintenance` is invalid because it describes activity rather than
authority.

Evidence references are classified before enforcement as `body-anchor`, `repo-path`,
`repo-path-anchor`, `openspec-change`, `openspec-spec-scenario`, `test-proof`, or
`registry-artifact`. `Accepted` rows need body evidence, `Amended` and `Clarified` rows need body,
repo, or spec evidence, `Mechanized` rows need code/spec/proof/registry/generated evidence or a
specific non-broad body anchor, and `Superseded` rows need supersession body or registry evidence.

---

## Required Structure

Primary ADR and DEC files must have:

- canonical file name: `adr-###-slug.md` or `dec-###-slug.md`;
- canonical H1: `# ADR-###: Title` or `# DEC-###: Title`;
- canonical decision frontmatter with `id`, `kind`, `status`, `owner`, `date`, `decision_version`,
  `decision_changed`, `record_reviewed`, `summary`, `supersedes`, `superseded_by`, and `links`;
- frontmatter fields in canonical order, followed by exactly one blank line before the H1;
- metadata block with status, dates, `Decision Version`, `Decision Change Date`,
  `Record Review Date`, scope, and reference map;
- `Decision Change Ledger` table with newest semantic decision change first;
- source-map coverage in the family index, dependency map, registry, and implementation link
  registry when the decision binds implementation paths.

Frontmatter is the machine-readable projection for both ADR and DEC primary records. Body metadata
is the human-readable mirror. `date`, `decision_version`, `decision_changed`, and `record_reviewed`
must match `Decision Date`, `Decision Version`, `Decision Change Date`, and `Record Review Date`.
`owner` and `summary` must be non-empty. `supersedes`, `superseded_by`, and `links` may be empty
when the record has no supersession edge or implementation link. When supersession fields are
populated, path and ID forms are both accepted only if they normalize to the same ADR/DEC IDs as the
body metadata.

Body metadata uses one canonical order. Shared fields are `Decision Makers`, `Status`,
`Decision Date`, `Decision Version`, `Decision Change Date`, `Record Review Date`, optional
`Supersedes`, optional `Superseded By`, `Scope`, and `Reference map`; ADR inserts `Priority` after
`Decision Makers` and `Constraints` before `Reference map`. The decision create command emits this
order, the update command normalizes it during semantic updates, metadata checks enforce it on all
primary records, and the family-symmetry check verifies that ADR/DEC templates teach the same
required-field order. Sample identifiers in READMEs and templates must use the real three-digit
record shape such as `ADR-000` or `DEC-000`.

Primary decision frontmatter must use lowercase canonical keys only. Old generic DocOS keys such as
`Status`, `Date`, or `updated` are invalid on primary ADR/DEC files because they split machine
authority from the decision lifecycle clocks.

---

## Supersession

Supersession rules:

- archived primary records must declare `Superseded By`;
- accepted records that replace older records should declare `Supersedes`;
- every declared target must exist;
- accepted records may supersede archived records;
- archived records may point to accepted records;
- supersession edges must not form cycles;
- a superseded record may be linked for history, but must not be cited as current truth.

---

## Implementation Links

Decision-to-code or decision-to-implementation links are required when a decision binds concrete
packages, commands, configs, specs, hooks, generated artifacts, or operational directories.

The registry must be bidirectional:

- ADRs use [`docs/decisions/adr/adr-code-links.md`](../../decisions/adr/adr-code-links.md);
- DECs use [`docs/decisions/dec/dec-code-links.md`](../../decisions/dec/dec-code-links.md).

The forward table is the authored source. The reverse table is derived from it in canonical path
order so a reader can start from code or config and find the governing decision. Forward table
impact cells must state the concrete authority effect of the decision on the listed paths; generic
placeholders such as `Governs ADR-001 implementation paths.` or `-` are invalid. After editing a
forward table, regenerate the derived side before running the check:

```bash
di-effect docs check quality adr-code-links --update-derived
di-effect docs check quality dec-code-links --update-derived
```

---

## Required Checks

Run these checks after any ADR/DEC change:

```bash
di-effect docs check quality adr-metadata
di-effect docs check quality adr-code-links
di-effect docs check quality dec-metadata
di-effect docs check quality dec-code-links
di-effect docs check quality decision-integrity
di-effect docs check quality decision-conflicts
di-effect docs check quality decision-artifacts
di-effect docs check quality decision-family-symmetry
di-effect docs check quality decision-version-guard
di-effect docs check quality decision-boundary
di-effect docs check quality version-history docs/architecture docs/guides docs/decisions/adr docs/decisions/dec docs/planning
di-effect docs decision refresh --check
di-effect docs decision check
di-effect docs decision staleness --review-window-days 90
di-effect docs decision drift --base-ref origin/dev --head-ref HEAD
di-effect docs decision spot-check
di-effect docs decision evidence-bundle --output var/evidence/decision-record-closeout/evidence.md
di-effect docs sync registry --check
di-effect docs artifacts control --check
di-effect docs toctree --check
```

Changed-scope policy runs the same checks for ADR and DEC surfaces. Full decision audits should use
the unscoped commands above.

---

## Closeout

Decision-record governance changes close through the
[Decision Record Governance Closeout Plan](../../operations/decision-record-closeout-plan.md). That
plan records the local closeout state, archive criteria, validation matrix, and residual policy so
routine ADR or DEC edits do not have to rediscover the governance boundary.

Local task closeout also reports the ADR/DEC decision surface it just integrated: primary records,
generated artifacts, implementation-link registries, governance docs, metadata artifacts, latest
ledger events, and category risk labels. That report is evidence for local closeout only; it does
not publish `task/*` or `integration/*` branches remotely.

---

## Maintenance Rules

- Add or move a primary record only with its family README, family index, dependency map,
  implementation links, and registry sync.
- Create primary records with `di-effect docs decision create ADR ...` or
  `di-effect docs decision create DEC ...` so the initial frontmatter, metadata mirror, and ledger
  row start from the same schema.
- Refresh generated decision indexes and dependency maps with `di-effect docs decision refresh`
  after adding, moving, accepting, superseding, or archiving a primary record.
- Prefer updating an existing decision over adding a new one when the subject and authority boundary
  are unchanged.
- Use `di-effect docs decision update --from-version ... --dry-run` before every semantic decision
  version change, then rerun without `--dry-run` after reviewing the planned transition.
- Use `di-effect docs decision supersede ... --dry-run` before replacing a decision, then rerun
  without `--dry-run` so the old archive move and the replacement edge land together.
- Use `di-effect docs decision archive` only for already-superseded records; it is a move command,
  not a substitute for a supersession decision.
- Create a new record when the ruling changes ownership, reverses prior authority, or establishes a
  new durable boundary.
- Do not preserve retired authority with forwarding records, alias shells, or compatibility
  exceptions outside the approved compatibility boundary.
- Keep prose concise: state the ruling, its reason, its consequences, and its evidence.

---

## Version History

| Version | Date       | Change                                                               |
| ------- | ---------- | -------------------------------------------------------------------- |
| 2.15    | 2026-05-14 | Fail closed on family registry and harden transactions and reports   |
| 2.14    | 2026-05-14 | Add post-closeout drift, staleness, spot-check, and evidence reports |
| 2.13    | 2026-05-14 | Add family registry, manifest, closeout report, and trace            |
| 2.12    | 2026-05-14 | Enforce primary metadata order and graph review lenses               |
| 2.11    | 2026-05-14 | Canonicalize body metadata order and three-digit samples             |
| 2.10    | 2026-05-14 | Add graph audit, closeout report, and lifecycle authoring            |
| 2.9     | 2026-05-14 | Add create CLI, diff guard, transaction, and graph model             |
| 2.8     | 2026-05-14 | Add family-symmetry gate and decision refresh command                |
| 2.7     | 2026-05-14 | Require resolvable ledger evidence and delta specificity             |
| 2.6     | 2026-05-13 | Define symmetric ADR/DEC family surfaces                             |
| 2.5     | 2026-05-13 | Reject broad-only ledger evidence anchors                            |
| 2.4     | 2026-05-13 | Require concrete ledger evidence in history gates                    |
| 2.3     | 2026-05-13 | Require machine-truth ordering and concrete link impact              |
| 2.2     | 2026-05-13 | Converge ADR and DEC frontmatter schema                              |
| 2.1     | 2026-05-13 | Require guarded decision update authoring                            |
| 2.0     | 2026-05-13 | Split decision change ledger from record review                      |
| 1.0     | 2026-05-12 | Define ADR/DEC operating model and quality gates                     |

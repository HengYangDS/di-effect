---
subject: di-effect:decision:dr-0041
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/README.md
    - ../../.config/checks/import-linter/import-linter.toml
decision_id: DR-0041
decision_status: accepted
owner: architecture-committee
date: 2026-04-11
decision_changed: 2026-12-01
record_reviewed: 2026-12-01
---

# DR-0041: MECE Package Ontology and Extension Modes

## Context

[DR-0040](dr-0040-package-topology-and-canonical-host-convergence.md) compresses the package set and
removes thin residue. This record goes one level deeper: it defines the package ontology after
destructive refactoring of overloaded hosts, and the extension modes the repository prefers.

The repository had two package problems at once:

- too many thin top-level packages that should never have been first-class roots;
- several retained large packages that were still semantic junk drawers.

The first problem was addressed in [DR-0040](dr-0040-package-topology-and-canonical-host-convergence.md).
The second remained: `di-effect-core` mixed kernel semantics with generic utility surfaces;
`di-effect-data` mixed contracts, registries, runtime, streaming and IO descriptions;
`di-effect-tooling` was many unrelated systems under one name; `di-effect-cli` was too narrow in
name for the local surface the repository needed; retired packages were residue buckets rather than
clean ontology anchors; and the package model read as one flattened list even though the repository
held a self-hosting system and a capability system under one kernel. The package array was not MECE.

The core question is which package ontology minimizes top-level entities while keeping every
retained package a single semantic owner, and which extension modes the repository prefers beyond
a bare plugin or optional dependency.

Five invariants shape the answer:

- One ontology per package: a retained package owns one kind of thing, not a bundle of loosely
  related responsibilities.
- Contracts before providers: provider-neutral declarations stay separate from provider-specific
  integrations.
- Capability before surface: domain semantics stay separate from delivery protocols and user
  entrypoints.
- Proof separation: verification support stays distinct from runtime realization.
- Compaction: a package that exists only for a historical implementation detail folds into a
  canonical host or disappears.

Three things are non-goals: preserving historical package names indefinitely, keeping a package
alive because it has publishable artifacts, and introducing a second ontology beside this one.

Three constraints frame the decision:

- Package count may shrink and files may move, but capability coverage and expressive power must
  not regress.
- Current-state enforcement: the packages that exist are the members of the workspace glob
  `packages/*`, and the import contracts refuse the removed names; this record defines the
  ontology.
- Local-first parallelism stays mandatory: worktree-first human and agent execution is the way
  work happens.

## Decision

The package array has one ontology: each retained package owns one kind of thing, and
[`packages/README.md`](../../packages/README.md) states what. The record once ruled a kernel
skeleton above the packages, with the anchors `tao`, `subject`, `transition` and `chronicle`, three
intermediate structures and four IR strata. The skeleton is withdrawn: its owners left the
repository on 2026-11-14 and 2026-11-15, no module or package is named after an anchor or a
stratum, and [DR-0037](dr-0037-ir-foundation-and-audit-envelope.md) owns the IR that exists.

The packages are ordered in layers by the import contract `product-layers`, not in tracks or roles.

The record keeps nine hosts; [`packages/README.md`](../../packages/README.md) states what each
owns.

Two of the target rows were shared boundary hosts: `di-effect-contracts` (role `contracts`,
provider-neutral declarations, schemas, registries and manifests) and `di-effect-surface` (role
`surface`, CLI, MCP, API and web invocation surfaces). Both existed from 2026-04-13 and left on
2026-11-14. Two were capability hosts under the `subject` role: `di-effect-ai` (provider-neutral
agent and model semantics) and `di-effect-security` (provider-neutral security semantics). Both
existed from 2026-02-01 and left on 2026-11-14. `di-effect-tooling` held the `operations` role and
left on 2026-11-14. The decisions on those hosts hold today in this respect: shared declarations
live beside the substrate that consumes them in `di-effect-core`, and the CLI accepts other
invocation shapes through the `di_effect_cli.plugins` entry point.

There is intentionally no target root package for `db`, `cloud`, `api`, `web`, or `perf`. Those are
staging shells or residue, not ontology owners.

The record fixes a scope for each host it keeps:

- `di-effect-core` is the execution substrate: result algebra, effect and computation semantics,
  the injector, scope lifecycle, keys, markers, registry, compiler, hooks and events, the kernel
  exceptions, the policy engine and rules of `di_effect_core.policy`, the optional-dependency
  catalog and serde, the shared collections, concurrency, diagnostics, graph, normalization,
  runtime and typing helpers, and the declarations that every package shares. It loads no
  configuration.
- `di-effect-stdlib` is the utility substrate: text, io, resources, configuration loading and the
  process environment, casting, typeguards, logging, and the generic interop and validation
  helpers.
- `di-effect-data` folds the data execution projections: dataframes, transforms, quality execution,
  connector orchestration and distributed data execution sit under one data root.
- `di-effect-governance` owns the product-side governance subjects: catalog, lineage, and audit
  and redaction policy.
- `di-effect-adapters` holds the code that loads the client of a backend or opens the connection to
  it, for databases, object stores, file transfer, HTTP sources, caches and brokers; a domain
  package keeps the semantics over a client it is given, and holds the client of the service that
  its domain is about. A data library whose subject is a format stays with the data platform even
  where it reaches storage through its own I/O for a remote path.
- `di-effect-observability` owns logging, metrics, tracing and the OpenTelemetry plugin over the
  core hooks.
- `di-effect-orchestration` owns orchestration compilation, the orchestrator platform projections,
  messaging, reactive, saga and the task-invocation runtime.
- `di-effect-cli` owns the console script, plugin discovery and the resource commands.
- `di-effect-test` owns fixtures, laws and testing utilities.

`RepoOS` and `DocOS` were reading names for repository self-hosting mechanisms, not package roots;
the hosts that realized them left on 2026-11-14.

The rationale is twofold. The design uses fewer true ontologies while keeping expressive power:
adapters absorb backend churn, and the core holds the declarations that every package shares, which
keeps `data` and `core` from becoming dumping grounds. Splitting by technology family fails because
`db`, `cloud`, `api`, `web`, `events` and `stream` describe technology families, not canonical
ownership.

## Alternatives Rejected

The record weighs three alternatives and adopts none:

- Keeping the package array after DR-0040 alone. It removes thin residue but preserves overloaded
  hosts; the record gives no further reason.
- Splitting large packages into many technology-named packages. It repeats historical fragmentation
  in a cleaner shape only.
- Keeping plugins and extras as the main extension path. It is too narrow: it does not cover
  contracts, surfaces, workers or artifacts.

## Consequences and Boundary

The decision brings four advantages: the package array becomes MECE at the ontology level, large
junk-drawer packages get a forced narrowing path, the extension strategy becomes richer than plugin
plus optional, and provider churn stops polluting capability and governance roots.

It brings one risk:

| Risk                           | Impact          | Level  | Mitigation                                           |
| ------------------------------ | --------------- | ------ | ---------------------------------------------------- |
| adapters absorb domain clients | mixed ownership | Medium | place by who builds the client before moving modules |

The boundary of the record: it governs package ontology and composition. It sets no requirement on
how a package lays out its internal modules. The
[appendix](dr-0041-mece-package-ontology-and-extension-modes/appendix.md) holds the fold map and the
examples of the extension modes.

## Evidence and Revisit

The kept owners are [`packages/README.md`](../../packages/README.md), which states what each of the
nine packages owns and cites this record as the package rationale,
[`CONTRIBUTING.md`](../../CONTRIBUTING.md) for the conventions, and
[`.config/checks/import-linter/import-linter.toml`](../../.config/checks/import-linter/import-linter.toml)
for the enforced dependency direction.

Checked on 2026-12-01, the code stands against the decision as follows:

- The five hosts that left on 2026-11-14 did so as follows: `di-effect-contracts` and
  `di-effect-surface` at commit `6aeb5da45`, `di-effect-ai` and `di-effect-security` at
  `6aeb5da45`, and `di-effect-tooling` at `85d392a43`. The `no-removed-distribution` contract
  refuses their names.
- Shared declarations sit beside the substrate in `di-effect-core`, as
  [`packages/README.md`](../../packages/README.md) states. Other invocation shapes reach the CLI
  through the `di_effect_cli.plugins` entry point; the CLI holds no gRPC, MCP or web handler module.
- The fold map holds for every row whose target still exists. The specialized computations (IO,
  Reader, State and Writer) are the modules `io`, `reader`, `state` and `writer` of
  `di_effect_core.computation`, the core ownership that [DR-0003](dr-0003-effect-standardization.md)
  and [DR-0017](dr-0017-hkt-simulation.md) cite.
- `di-effect-adapters` holds the clients of databases (SQLite among them), object stores, file
  transfer (FTP and SFTP), HTTP requests, caches and brokers. The modules of other packages that are
  named after a provider load no client of such a backend: they hold semantics over a client they
  are given, run a data library in process (a format library, or a quality engine), or are the
  client of a domain's own service, such as
  `di_effect_data.checkpoints.stores` (postgres, redis), `di_effect_data.io.storage` (delta),
  `di_effect_data.io.tabular` (pandas, Polars, PyArrow), `di_effect_data.runtime.clients` (Dask,
  Ray), `di_effect_data.quality.engines` (Great Expectations), `di_effect_orchestration.platforms`
  (Airflow, Dagster, Prefect, DolphinScheduler), `di_effect_governance.catalog` (OpenMetadata),
  `di_effect_governance.lineage.openlineage` and the OpenTelemetry plugin of
  `di_effect_observability.plugins`. Delta Lake reaches an object store through its own I/O for a
  remote path; the owner placed it with the data platform on 2026-12-01, as a format library.
- On 2026-12-01 the invariants "Governance before tooling" and "System and capability clarity" left
  with the tooling host and the self-hosting half of governance, and the constraint that the kernel
  skeleton is the highest rule left with the skeleton. With them left the advantage that repository
  self-governance gets a semantic home, and two risk rows: a new contracts host becoming a second
  junk drawer, which left with that host, and a destructive migration, whose six waves have each
  been carried out or reversed (below). The third risk, placing modules in adapters too
  mechanically, is restated for the placement rule.
- Of the record's six waves, waves 1 and 5 were carried out and reversed on 2026-11-14, when the
  contracts and surface hosts left. Wave 3 merged the data execution projections into
  `di-effect-data` and holds; wave 4 leaves no standalone performance package; wave 2 narrowed the
  core to the scope above; wave 6 moved the backend clients into `di-effect-adapters`, under the
  placement rule above.

Revisit if a package no longer owns one kind of thing, or a growth case needs a package that no
current host can hold.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P0. The record
changed as follows:

| Version | Date       | Class     | Change                                                                                    |
| ------- | ---------- | --------- | ----------------------------------------------------------------------------------------- |
| 1.4     | 2026-12-01 | Amended   | Withdraw the kernel skeleton, strata and tracks; state the core's scope; client placement |
| 1.3     | 2026-11-14 | Amended   | List the nine kept hosts; withdraw the contracts, surface, ai, security and tooling hosts |
| 1.2     | 2026-05-12 | Clarified | Align shared surface ownership with the physical surface package                          |
| 1.1     | 2026-04-11 | Amended   | Reframe the ontology as system and capability tracks plus shared shells                   |
| 1.0     | 2026-04-11 | Accepted  | Initial first-principles package ontology and extension mode redesign                     |

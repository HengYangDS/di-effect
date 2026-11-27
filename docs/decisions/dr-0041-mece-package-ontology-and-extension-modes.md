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
decision_changed: 2026-11-14
record_reviewed: 2026-11-15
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

Seven invariants shape the answer:

- One ontology per package: a retained package owns one kind of thing, not a bundle of loosely
  related responsibilities.
- Contracts before providers: provider-neutral declarations stay separate from provider-specific
  integrations.
- Capability before surface: domain semantics stay separate from delivery protocols and user
  entrypoints.
- Governance before tooling: policy and state-machine meaning must not be buried inside build
  helpers.
- System and capability clarity: package design must make the self-hosting system and the
  capability system readable without creating a second kernel.
- Proof separation: verification support stays distinct from runtime realization.
- Compaction: a package that exists only for a historical implementation detail folds into a
  canonical host or disappears.

Three things are non-goals: preserving historical package names indefinitely, keeping a package
alive because it has publishable artifacts, and introducing a second ontology beside this one.

Four constraints frame the decision:

- Package count may shrink and files may move, but capability coverage and expressive power must
  not regress.
- Current-state enforcement: the record left the tracking of the packages that physically exist
  to the machine-readable package metadata policy, and defined only the target ontology and the
  migration direction. That policy left with the repository tooling on 2026-11-14.
- Local-first parallelism stays mandatory: worktree-first human and agent execution is the way
  work happens.
- The kernel skeleton below is the highest rule. Package names, folder layout, surface count,
  provider count, worker count and deployment form are replaceable; the anchors are not.

## Decision

Name a package plan that conflicts with the kernel skeleton and the plan is wrong. The anchors are
`tao` (objective function and invariants), `subject` (a governed semantic object with one owner),
`transition` (governed movement over one or more subjects) and `chronicle` (canonical judged
execution memory).

Between the anchors and the shells sit three intermediate structures, not parallel truth centers:
`contract` (a stable typed declaration and schema), `ir` (a normalized internal representation that
survives shell churn) and `inscription` (tracked marked output carried into or out of chronicle
judgment). Everything else is a replaceable shell: `package`, `surface`, `adapter`, `worker`,
`artifact`, `projection` and `proof`. The governing chain is tao, subject, contract, ir, transition,
inscription, chronicle, then evolve, and it is more fundamental than any package boundary.

IR is mandatory because without it the system keeps four couplings: contracts directly to
providers, contracts directly to surfaces, runtime execution directly to source documents, and
chronicle rows directly to ad hoc command output. Those couplings are the root cause of repeated
rewrites and broken reuse. IR is stratified into four levels so that one IR does not carry design
meaning, runtime payload and durable evidence at once:

- `semantic_ir`: provider-neutral meaning of a capability, such as pipeline IR, policy IR, lineage
  IR or task kernel IR.
- `projection_ir`: normalized material ready for surface or provider compilation, such as an MCP
  composition model, a CLI command model or an API route model.
- `execution_ir`: runtime-ready transition payloads and worker inputs, such as run plans and
  dispatch units.
- `chronicle_ir`: durable judged facts and evidence rows.

The compiler direction runs from subject through contract, ir, transition and inscription to
chronicle. The reverse directions are forbidden: provider to contract, surface to capability
semantics, evidence export to source truth. `proof` and `projection` close over the chain; they do
not replace it.

The package array derives from two semantic tracks plus one shared track: `shared` for substrate and
boundary shells used by both rails, `system` for the self-hosting system, and `capability` for the
di-effect capability system. Within the tracks the roles are `kernel`, `utility`, `contracts`,
`subject`, `surface`, `adapter`, `operations` and `proof`. The `contracts` and `operations` roles
stay defined and have no host in the current set.

The record's target array holds fourteen hosts. Nine exist today:

| Track        | Role      | Canonical package         | Meaning                                                 |
| ------------ | --------- | ------------------------- | ------------------------------------------------------- |
| `shared`     | `kernel`  | `di-effect-core`          | pure kernel semantics                                   |
| `shared`     | `utility` | `di-effect-stdlib`        | generic utility substrate                               |
| `shared`     | `adapter` | `di-effect-adapters`      | provider-specific integrations and backend bindings     |
| `shared`     | `proof`   | `di-effect-test`          | shared verification helpers and fixtures                |
| `system`     | `subject` | `di-effect-governance`    | catalog, lineage and policy semantics over product data |
| `system`     | `surface` | `di-effect-cli`           | local human and agent interaction shell for the product |
| `capability` | `subject` | `di-effect-data`          | data-domain runtime and transforms                      |
| `capability` | `subject` | `di-effect-orchestration` | provider-neutral orchestration semantics                |
| `capability` | `subject` | `di-effect-observability` | provider-neutral observation semantics                  |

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
staging shells or residue, not ontology anchors. The record treated `di-effect-cli` differently:
its substance was predominantly repository-system interaction, so it stayed the canonical system
surface instead of becoming a shared invocation root.

The record fixes a scope for each host it keeps:

- `di-effect-core` owns result algebra, effect and computation semantics, the injector, scope
  lifecycle, keys, markers, registry, compiler, kernel exceptions, and the optional-dependency
  catalog and serde that other packages consume.
- `di-effect-stdlib` is the utility substrate: text, io, resources, config loading, casting,
  typeguards, and the generic collections, graph, serialization and validation helpers.
- `di-effect-data` folds the data execution projections: dataframes, transforms, quality execution,
  connector orchestration and distributed data execution sit under one data root.
- `di-effect-governance` owns the product-side governance subjects: catalog, lineage, and access,
  audit and redaction policy.
- `di-effect-adapters` owns the backend hosts for its provider families: databases, caches, object
  stores, messaging and integrations.
- `di-effect-observability` owns logging, metrics, tracing and the OpenTelemetry plugin over the
  core hooks.
- `di-effect-orchestration` owns orchestration compilation, the orchestrator platform projections,
  messaging, reactive, saga and the task-invocation runtime.
- `di-effect-cli` owns the console script, plugin discovery and the resource commands.
- `di-effect-test` owns fixtures, laws and testing utilities.

`RepoOS` and `DocOS` are reading names for repository self-hosting mechanisms, not package roots.
The record placed their realization inside the system track and the shared shells: governance
meaning in `di-effect-governance`, automation and operations in `di-effect-tooling`, invocation
surfaces in `di-effect-surface` and provider shells in `di-effect-adapters`.

The rationale is threefold. The design uses fewer true ontologies than the old repository while
increasing expressive power, because contracts absorb scattered declaration truth, adapters absorb
vendor churn, surface absorbs invocation protocols and governance absorbs self-evolution semantics,
which keeps `data`, `core` and `tooling` from becoming perpetual dumping grounds. Splitting by
technology family fails because `db`, `cloud`, `api`, `web`, `events` and `stream` describe
technology families, not canonical ownership; they are projections of adapter or surface concerns.
A contracts host is worth a new package because without it every capability package keeps
re-embedding its own registries, schemas and manifests, which is the root cause of repeated
duplication and broken single-source truth.

The shared track is not a third semantic center. It owns only what both rails need, and the
`subject` role name replaces `capability` as the general role because `di-effect-governance` is not
one business capability.

## Alternatives Rejected

The record weighs three alternatives and adopts none:

- Keeping the package array after DR-0040 alone. It removes thin residue but preserves overloaded
  hosts; the record gives no further reason.
- Splitting large packages into many technology-named packages. It repeats historical fragmentation
  in a cleaner shape only.
- Keeping plugins and extras as the main extension path. It is too narrow: it does not cover
  contracts, surfaces, workers or artifacts.

## Consequences and Boundary

The decision brings five advantages: the package array becomes MECE at the ontology level, large
junk-drawer packages get a forced narrowing path, the extension strategy becomes richer than plugin
plus optional, provider churn stops polluting capability and governance roots, and repository
self-governance gets a clear semantic home.

It brings three risks:

| Risk                                              | Impact            | Level  | Mitigation                                                                     |
| ------------------------------------------------- | ----------------- | ------ | ------------------------------------------------------------------------------ |
| migration is more destructive than DR-0040        | short-term churn  | High   | keep the current-state machine policy while landing the waves in order         |
| a new contracts host becomes a second junk drawer | declaration drift | Medium | allow only immutable schemas, registries, manifests and typed contract models  |
| surface and adapters are created too mechanically | mixed ownership   | Medium | classify by invocation versus backend-provider ownership before moving modules |

The boundary of the record: it governs package ontology and composition. It sets no requirement on
how a package lays out its internal modules. The mitigation in the first risk row named the
package metadata policy, which left on 2026-11-14. The
[appendix](dr-0041-mece-package-ontology-and-extension-modes/appendix.md) holds the
structural-skeleton tables, the fold map and the growth cases.

## Evidence and Revisit

The kept owners are [`packages/README.md`](../../packages/README.md), which states what each of the
nine packages owns and cites this record as the package rationale,
[`CONTRIBUTING.md`](../../CONTRIBUTING.md) for the conventions, and
[`.config/checks/import-linter/import-linter.toml`](../../.config/checks/import-linter/import-linter.toml)
for the enforced dependency direction.

Checked on 2026-11-15 at head `3749e56fc`, the code stands against the decision as follows:

- Nine packages exist where the target array holds fourteen. The five that left did so on
  2026-11-14: `di-effect-contracts` and `di-effect-surface` at commit `6aeb5da45`,
  `di-effect-ai` and `di-effect-security` at `6aeb5da45`, and `di-effect-tooling` at
  `85d392a43`. The `no-removed-distribution` contract refuses their names.
- Shared declarations sit beside the substrate in `di-effect-core`, as
  [`packages/README.md`](../../packages/README.md) states. Other invocation shapes reach the CLI
  through the `di_effect_cli.plugins` entry point; the CLI holds no gRPC, MCP or web handler module.
- The fold map holds for every row whose target still exists; the appendix table marks the row
  whose target left. The specialized computations (IO, Reader, State and Writer) are the modules
  `io`, `reader`, `state` and `writer` of `di_effect_core.computation`, the core ownership that
  [DR-0003](dr-0003-effect-standardization.md) and [DR-0017](dr-0017-hkt-simulation.md) cite.
- The narrowing of core was not completed as the record describes it. `di_effect_core` still holds
  `normalize`, `optional`, `graph`, `serde` and `ir`, and `di_effect_stdlib` still holds `interop`,
  `runtime` and `serialization`. `packages/README.md` states the kept placement.
- No module names the four IR stratum names or `inscription`. The packages `di_effect_core.ir`,
  `di_effect_data.ir` and `di_effect_orchestration.contracts` carry the concept; the stratum names
  stay a target vocabulary.
- Provider-named modules live outside `di-effect-adapters` as well:
  `di_effect_data.checkpoints.stores` (postgres, redis), `di_effect_data.io.storage` (delta) and
  `di_effect_data.io.tabular` (pandas frames), `di_effect_orchestration.stream` (kafka, rabbitmq)
  and `di_effect_orchestration.runtime.web_flask_app`, `di_effect_governance.catalog` (DataHub and
  OpenMetadata) and `di_effect_governance.lineage.openlineage`, and the OpenTelemetry plugin in
  `di_effect_observability.plugins`. The rule that capability packages stay provider-neutral
  wherever possible still holds as the Wave 6 direction.
- The reason the record gave for the track of `di-effect-cli` no longer describes the package:
  the repository control-plane commands left it on 2026-11-14, and it keeps the console script,
  plugin discovery and the resource commands. The record has not ruled on its track again.
- Of the realization the record gave `RepoOS` and `DocOS`, the tooling and surface hosts left on
  2026-11-14 and the self-hosting half of governance with them; the naming rule is what holds.
- The self-hosting half of governance left on 2026-11-14: `di_effect_governance.kernel` went at
  commit `6aeb5da45`, and the repository kernel text `system/tao.md` went on 2026-11-15 at commit
  `34d275574`. The package keeps catalog, lineage, policy and runtime over product data.
- Waves 1 and 5 were carried out and then reversed in part on 2026-11-14. Wave 1 created the
  `di-effect-contracts` host on 2026-04-13 at commit `cb436422d` and moved the declarative models
  into it; the host left on 2026-11-14. Wave 5 moved invocation surfaces into `di-effect-surface`;
  that host left on 2026-11-14. Wave 2 narrowed core only in part, as stated above; Wave 3 merged
  the data execution projections into `di-effect-data`, which holds today; Wave 4 leaves no
  standalone performance package; Wave 6 moved the data-side provider clients into
  `di-effect-adapters`, and the remaining provider modules are listed above.

Revisit if a growth or replacement case in the appendix moves subject, contract, IR, transition or
chronicle ownership into a replaceable shell.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P0. The record
changed as follows:

| Version | Date       | Class     | Change                                                                                    |
| ------- | ---------- | --------- | ----------------------------------------------------------------------------------------- |
| 1.3     | 2026-11-14 | Amended   | List the nine kept hosts; withdraw the contracts, surface, ai, security and tooling hosts |
| 1.2     | 2026-05-12 | Clarified | Align shared surface ownership with the physical surface package                          |
| 1.1     | 2026-04-11 | Amended   | Reframe the ontology as system and capability tracks plus shared shells                   |
| 1.0     | 2026-04-11 | Accepted  | Initial first-principles package ontology and extension mode redesign                     |

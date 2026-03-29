# Full Mechanism Coverage and Convergence Map

- **Status**: Active
- **Last Updated**: 2026-03-27

## Purpose

Prove that the claim-centric living system defined in
[BP-023 Claim-Centric Living System Blueprint](./bp-023-claim-centric-living-system-blueprint.md)
fully subsumes the current repository-wide
mechanism landscape without creating a second truth center.

This blueprint is the "no omissions" convergence map. If an active mechanism family exists in this
repository and it is not represented here, the target design is incomplete.

---

## Relationship To Existing Blueprints

1. [BP-001 Repository Mechanism Landscape](./bp-001-repository-mechanism-landscape.md) records
   the current mechanism landscape.

1. [BP-022 Repo Ontology and RepoOS Control Plane](./bp-022-repo-ontology-and-repoos-control-plane.md)
   defines the RepoOS ontology and repo control inputs.

1. [BP-023 Claim-Centric Living System Blueprint](./bp-023-claim-centric-living-system-blueprint.md)
   defines the target semantic kernel.

1. This document maps every active mechanism family into that kernel and classifies each one as
   `keep`, `absorb`, `generate`, or `retire`.

---

## Coverage Baseline

Current tracked scale visible from active repository surfaces on 2026-03-27:

1. `31` package assemblies under [`packages/`](../../../packages/)
1. `17` tool stacks under [`tools/`](../../../tools/README.md)
1. `14` script subroots under [`scripts/`](../../../scripts/README.md)
1. `21` OpenSpec capability roots under [`openspec/specs/README.md`](../../../openspec/specs/README.md)
1. `12` tracked skills under [`skills/`](../../../skills/README.md)
1. `10` DocOS control files under [`docs/_meta/`](../../_meta/)
1. `8` RepoOS meta control files under [`.config/tooling/repo/meta/README.md`](../../../.config/tooling/repo/meta/README.md)
1. `98` repo policy/control TOML files under [`package_metadata.toml`](../../../.config/tooling/repo/package_metadata.toml), [`doc_naming.toml`](../../../.config/tooling/repo/doc_naming.toml), and the broader [`.config/tooling/repo/`](../../../.config/tooling/repo/) `*.toml` family
1. `137` policy steps, `126` policy tools, `53` pre-commit hooks, and `17` tool stacks listed in
   [docs/\_generated/quality_tooling_inventory.md](../../_generated/quality_tooling_inventory.md)

The target system is only acceptable if every one of those active surfaces is either:

1. kept as local canonical truth
1. absorbed as rule/control input
1. attached as proof or projection leaves
1. generated as disposable derived output
1. retired with an explicit bounded sunset

---

## Coverage Laws

### Full Coverage Law

Every active mechanism family must map to exactly one primary claim cluster.

### No-Island Law

The target kernel must not create a parallel architecture island. It may only:

1. resolve existing owner truths
1. compile rule surfaces
1. attach proof and projection leaves
1. generate bounded capsules and graph edges
1. retire duplicate or obsolete surfaces

### Local-Owner Preservation Law

Domain-local truths remain in their natural roots. The graph stores ownership and relation edges,
not duplicate local semantics.

### Read-Only Archive Law

Historical evidence remains queryable, but archived and deprecated surfaces do not regain active
authority through convenience access paths.

---

## Disposition Vocabulary

| Term       | Meaning                                                                 |
| ---------- | ----------------------------------------------------------------------- |
| `keep`     | local surface remains canonical for its owned semantics                 |
| `absorb`   | surface remains local, but its semantics are compiled into kernel graph |
| `generate` | surface becomes derived-only output                                     |
| `retire`   | surface is removed after migration closure                              |

---

## Claim Cluster Set

| Claim cluster           | Responsibility                                                   | Canonical owner surfaces kept local                                                                                                                                                                                                                                                                                                                                                                            |
| ----------------------- | ---------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `kernel-governance`     | kernel law, profile, exception, capsule, and universal gate      | future `system/*`, blueprint authority chain                                                                                                                                                                                                                                                                                                                                                                   |
| `openspec-truth`        | live capability truth, active change truth, schema truth         | [`openspec/specs/README.md`](../../../openspec/specs/README.md), [`openspec/changes/README.md`](../../../openspec/changes/README.md), [`openspec/config.yaml`](../../../openspec/config.yaml), and [`openspec/schemas/di-effect-spec-driven/schema.yaml`](../../../openspec/schemas/di-effect-spec-driven/schema.yaml)                                                                                         |
| `decision-truth`        | architecture/process decisions and authoritative architecture    | [`docs/adr/adr-index.md`](../../adr/adr-index.md), [`docs/dec/README.md`](../../dec/README.md), active blueprint chain                                                                                                                                                                                                                                                                                         |
| `docos-governance`      | docs registry, redirects, stable paths, ownership, catalog       | [`docs/_meta/registry.toml`](../../_meta/registry.toml), [`docs/_meta/stable_paths.toml`](../../_meta/stable_paths.toml), and related DocOS control files                                                                                                                                                                                                                                                      |
| `repoos-governance`     | repo ontology, surface roles, projection contracts, policy input | [`.config/tooling/repo/meta/README.md`](../../../.config/tooling/repo/meta/README.md), [`package_metadata.toml`](../../../.config/tooling/repo/package_metadata.toml), [`doc_naming.toml`](../../../.config/tooling/repo/doc_naming.toml), and related `.config/tooling/repo/*.toml` files                                                                                                                     |
| `work-control`          | executable work-state routing and provider ownership             | [`.config/tooling/repo/work_tracking.toml`](../../../.config/tooling/repo/work_tracking.toml), [`scripts/run/run_work_tracking_provider.py`](../../../scripts/run/run_work_tracking_provider.py), [`tools/youtrack/README.md`](../../../tools/youtrack/README.md), and related GitLab integration surfaces                                                                                                     |
| `collaboration-runtime` | seat model, lease model, handoff, agent defaults, skill routing  | [`rules/agents/agents.md`](../../../rules/agents/agents.md), [`skills/README.md`](../../../skills/README.md), [`.config/tooling/agents/profiles/README.md`](../../../.config/tooling/agents/profiles/README.md), [`.config/tooling/agents/score.toml`](../../../.config/tooling/agents/score.toml), [`.config/tooling/agents/git.toml`](../../../.config/tooling/agents/git.toml), and `var/tools/agents/`     |
| `mcp-assembly`          | MCP assembly, bridge policy, rendered client configs             | [`.config/tooling/mcp/assembly.toml`](../../../.config/tooling/mcp/assembly.toml), [`.config/tooling/mcp/catalog.toml`](../../../.config/tooling/mcp/catalog.toml), [`tools/mcp/README.md`](../../../tools/mcp/README.md), generated local client configs                                                                                                                                                      |
| `proof-fabric`          | checks, test lanes, policy loops, runbooks, evidence closure     | [`scripts/README.md`](../../../scripts/README.md), [`testing-strategy.md`](../../guides/reference/testing-strategy.md), [`scripts/run/run_tests.py`](../../../scripts/run/run_tests.py), [`docs/guides/reference/runbook-registry.md`](../../guides/reference/runbook-registry.md), [`.config/ci/README.md`](../../../.config/ci/README.md), and [`.pre-commit-config.yaml`](../../../.pre-commit-config.yaml) |
| `runtime-shells`        | Docker-first runtime, tool stacks, execution boundary            | [`tools/README.md`](../../../tools/README.md), [`.config/tooling/repo/execution_boundary.toml`](../../../.config/tooling/repo/execution_boundary.toml), [`.config/tooling/repo/tool_stack_registry.toml`](../../../.config/tooling/repo/tool_stack_registry.toml), launcher contracts                                                                                                                          |
| `opportunity-evolution` | telemetry-driven opportunity discovery and auto-improvement      | [`discover_skill_opportunities.py`](../../../scripts/maintenance/discover_skill_opportunities.py), [`sync_refactor_opportunity_tasks.py`](../../../scripts/maintenance/sync_refactor_opportunity_tasks.py), [`skill_opportunity_runtime.py`](../../../scripts/maintenance/skill_opportunity_runtime.py), telemetry streams, and opportunity materializers                                                      |
| `capability-landscape`  | code assemblies, examples, resources, architecture realizations  | [`packages/`](../../../packages/), [`examples/README.md`](../../../examples/README.md), [`resources/README.md`](../../../resources/README.md), and [`docs/architecture/README.md`](../../architecture/README.md)                                                                                                                                                                                               |
| `historical-memory`     | archive, deprecated baselines, migration traceability            | [`openspec/changes/archive/README.md`](../../../openspec/changes/archive/README.md), archive sections under [`docs/planning/README.md`](../../planning/README.md), deprecated baseline docs retained as memory                                                                                                                                                                                                 |

These clusters are project-profile bindings over the reusable kernel contract from
[BP-023](./bp-023-claim-centric-living-system-blueprint.md). The generic kernel remains stable;
this repository specializes it by binding local owner surfaces, proof leaves, and projections into
these clusters.

---

## Top-Level Root Coverage

| Root or stable entrypoint                                                                                       | Dominant role now                               | Target plane                     | Primary claim cluster(s)                                                                       | Disposition                      |
| --------------------------------------------------------------------------------------------------------------- | ----------------------------------------------- | -------------------------------- | ---------------------------------------------------------------------------------------------- | -------------------------------- |
| [`README.md`](../../../README.md), [`AGENTS.md`](../../../AGENTS.md), [`justfile`](../../../justfile), CI roots | stable human/agent entrypoints and wrappers     | `Rule` + `Realization` + `Proof` | `kernel-governance`, `proof-fabric`                                                            | `keep + absorb`                  |
| [`.config/`](../../../.config/README.md)                                                                        | repo control, policy, runtime, and tool inputs  | `Rule`                           | `repoos-governance`, `work-control`, `mcp-assembly`, `runtime-shells`, `collaboration-runtime` | `keep + absorb`                  |
| [`.ai/`](../../../.ai/), [`.aiassistant/`](../../../.aiassistant/)                                              | local client materializations                   | derived                          | `mcp-assembly`                                                                                 | `generate only`                  |
| [`docs/`](../../README.md)                                                                                      | decision truth, SSOT, narratives, archives      | `Truth` + `Rule` + `Realization` | `decision-truth`, `docos-governance`, `historical-memory`                                      | `keep + absorb + retire residue` |
| [`openspec/`](../../../openspec/)                                                                               | live behavior truth and change truth            | `Truth`                          | `openspec-truth`                                                                               | `keep + absorb`                  |
| [`packages/`](../../../packages/)                                                                               | code realization assemblies                     | `Realization`                    | `capability-landscape`, adapter hosts in other clusters                                        | `keep + absorb`                  |
| [`scripts/`](../../../scripts/README.md)                                                                        | proof, projection, orchestration, discovery     | `Realization` + `Proof`          | `proof-fabric`, `opportunity-evolution`                                                        | `keep + absorb`                  |
| [`skills/`](../../../skills/README.md)                                                                          | tracked workflow projection layer               | `Realization`                    | `collaboration-runtime`                                                                        | `keep + absorb`                  |
| [`tests/`](../../../tests/)                                                                                     | executable proof sets                           | `Proof`                          | `proof-fabric`                                                                                 | `keep + absorb`                  |
| [`tools/`](../../../tools/README.md)                                                                            | environment shells and compose/runtime wrappers | `Realization`                    | `runtime-shells`, `mcp-assembly`, `work-control`                                               | `keep + absorb`                  |
| `var/`                                                                                                          | runtime state, evidence, telemetry, caches      | `State`                          | `collaboration-runtime`, `proof-fabric`, `opportunity-evolution`                               | `keep + generate`                |
| [`examples/`](../../../examples/README.md), [`resources/`](../../../resources/README.md)                        | reference realizations and non-code substrate   | `Realization`                    | `capability-landscape`                                                                         | `keep + absorb`                  |

Nothing active remains outside this root map.

---

## Mechanism Convergence Matrix

### Truth And Rule Owners

| Mechanism family                 | Current owner/control surface                                                                                                                                                                        | Semantic role now                                  | Disposition                | Target claim cluster                | Target proof set                                          | Target projection                          | Wave | Notes / sunset                                  |
| -------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------- | -------------------------- | ----------------------------------- | --------------------------------------------------------- | ------------------------------------------ | ---- | ----------------------------------------------- |
| OpenSpec live capability specs   | [`openspec/specs/README.md`](../../../openspec/specs/README.md), sibling `capability.toml`, and families/template files                                                                              | normative live behavior truth                      | `keep + absorb`            | `openspec-truth`                    | `openspec validate`, taxonomy/routing checks              | claim graph edges, claim capsules          | 2    | canonical owner remains local                   |
| OpenSpec active changes          | [`openspec/changes/README.md`](../../../openspec/changes/README.md)                                                                                                                                  | normative change intent and delivery decomposition | `keep + absorb`            | `openspec-truth`                    | change completeness, delta validation, archive layout     | task capsules, change routing summaries    | 2    | no central duplicate change model               |
| OpenSpec schema/config surface   | [`openspec/config.yaml`](../../../openspec/config.yaml), [`openspec/schemas/di-effect-spec-driven/schema.yaml`](../../../openspec/schemas/di-effect-spec-driven/schema.yaml), templates              | repository-local OpenSpec semantics extension      | `keep + absorb`            | `openspec-truth`                    | schema validate, spec toolchain probe                     | resolved schema bindings in kernel profile | 2    | CLI semantics remain primary                    |
| ADR current set                  | [`docs/adr/adr-index.md`](../../adr/adr-index.md)                                                                                                                                                    | architecture decision authority                    | `keep + absorb`            | `decision-truth`                    | ADR metadata, ADR code links, superseded-ref checks       | decision summary projection                | 2    | local decision truth stays local                |
| DEC current set                  | [`docs/dec/README.md`](../../dec/README.md)                                                                                                                                                          | tooling/process decision authority                 | `keep + absorb`            | `decision-truth`                    | DEC metadata and link integrity gates                     | decision summary projection                | 2    | no duplication into system graph                |
| Blueprint authority chain        | [docs/operations/blueprint/README.md](./README.md), [bp-020](./bp-020-blueprint-authority-and-historical-entry-map.md), active blueprint set                                                         | executable architecture authority ordering         | `keep + absorb`            | `decision-truth`                    | doc registry, naming, authority-chain consistency         | boot capsule authority slice               | 1    | this document joins that chain                  |
| DocOS control plane              | [`docs/_meta/registry.toml`](../../_meta/registry.toml), [`docs/_meta/stable_paths.toml`](../../_meta/stable_paths.toml), and related DocOS control files                                            | docs-domain registry/control plane                 | `keep + absorb`            | `docos-governance`                  | DocOS registry, orphan, contract, uniqueness, stable-path | docs graph edges, docs capsules            | 2    | DocOS remains docs-domain owner                 |
| RepoOS meta plane                | [`.config/tooling/repo/meta/README.md`](../../../.config/tooling/repo/meta/README.md)                                                                                                                | repo-wide ontology and projection control inputs   | `keep + absorb`            | `repoos-governance`                 | repo ontology validation and projection checks            | repo ontology graph and summaries          | 2    | RepoOS is absorbed, not displaced               |
| Repo policy families             | [`package_metadata.toml`](../../../.config/tooling/repo/package_metadata.toml), [`doc_naming.toml`](../../../.config/tooling/repo/doc_naming.toml), and related `.config/tooling/repo/*.toml` files  | repository rule/control input surface              | `keep + absorb`            | `repoos-governance`                 | policy registry validation, per-policy checks             | kernel profile bindings                    | 2    | profile binds policy families to claims         |
| Rules and guidelines             | [`rules/README.md`](../../../rules/README.md), [`rules/agents/agents.md`](../../../rules/agents/agents.md), [`rules/guidelines.md`](../../../rules/guidelines.md), and related rule surfaces         | human/agent operating rules                        | `keep + absorb`            | `collaboration-runtime`             | link integrity, rule/SSOT alignment                       | boot capsule collaboration slice           | 2    | rules stay concise entrypoints                  |
| Tracked skills and interfaces    | [`skills/README.md`](../../../skills/README.md), per-skill [`interface.yaml`](../../../skills/di-effect-ssot-doc-governance/agents/interface.yaml), and other `skills/*/agents/interface.yaml` files | tracked workflow layer for humans and agents       | `keep + absorb`            | `collaboration-runtime`             | skills registry and interface validation                  | skill routing capsule                      | 2    | host-specific wrappers remain non-authoritative |
| Active planning/cutover surfaces | [`docs/planning/README.md`](../../planning/README.md), especially active cutover and ecosystem maps                                                                                                  | transitional execution planning and migration      | `absorb + retire residue`  | `work-control`, `historical-memory` | doc governance plus cutover-specific drills               | migration ledger projections               | 5-8  | keep only still-executable planning truth       |
| Historical planning/archive set  | archive sections under [`docs/planning/README.md`](../../planning/README.md), historical blueprint evidence                                                                                          | read-only migration memory                         | `keep as read-only memory` | `historical-memory`                 | archive integrity, redirects, orphan checks               | archive index                              | 8    | never re-promote to active authority            |

### Execution, Collaboration, And Runtime Coordination

| Mechanism family                    | Current owner/control surface                                                                                                                                                                                                                                                                                                                                | Semantic role now                                 | Disposition                      | Target claim cluster                      | Target proof set                                           | Target projection                         | Wave | Notes / sunset                                   |
| ----------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------- | -------------------------------- | ----------------------------------------- | ---------------------------------------------------------- | ----------------------------------------- | ---- | ------------------------------------------------ |
| Work-tracking policy and lock       | [`.config/tooling/repo/work_tracking.toml`](../../../.config/tooling/repo/work_tracking.toml), provider-lock checks, cutover scripts                                                                                                                                                                                                                         | provider ownership and master selection           | `keep + absorb`                  | `work-control`                            | provider readiness, single-master, adapter-only, reconcile | work-control claim capsules               | 2    | kernel resolves; provider remains local          |
| YouTrack local-first surface        | [`tools/youtrack/README.md`](../../../tools/youtrack/README.md), [`tools/mcp/mcp.youtrack.shared.example.json`](../../../tools/mcp/mcp.youtrack.shared.example.json), and [`bootstrap_agentic_team_workspace.py`](../../../scripts/ops/bootstrap_agentic_team_workspace.py)                                                                                  | local executable task-state provider              | `keep + absorb`                  | `work-control`                            | local stack smoke, channel PoC, master-switch drills       | provider capability bindings              | 2-4  | target single master after cutover               |
| GitLab execution surface            | CI/workflow/mirror paths, provider adapters, release linkage                                                                                                                                                                                                                                                                                                 | current default execution truth and mirror        | `keep + absorb + demote`         | `work-control`                            | reconcile, provider boundary, release path checks          | mirror status projections                 | 2-4  | demote to adapter/mirror when cutover closes     |
| Legacy control-plane CLI/runtime    | [`packages/di-effect-cli/src/di_effect_cli/agents/cli.py`](../../../packages/di-effect-cli/src/di_effect_cli/agents/cli.py) and related automation                                                                                                                                                                                                           | local coordination runtime and task-board residue | `absorb then retire`             | `collaboration-runtime`                   | state projection, handoff, control-plane contract checks   | migration adapters only during transition | 3-8  | not a final semantic owner                       |
| Local coordination runtime state    | `var/tools/agents/*`                                                                                                                                                                                                                                                                                                                                         | lease files, local board, telemetry views         | `keep as runtime state`          | `collaboration-runtime`                   | doctor/focus/watch/autopilot health checks                 | board, heartbeat, handoff capsules        | 6    | remains auxiliary, never SSOT                    |
| Agent profiles and seat templates   | [`.config/tooling/agents/profiles/README.md`](../../../.config/tooling/agents/profiles/README.md), [`.config/tooling/agents/score.toml`](../../../.config/tooling/agents/score.toml), [`.config/tooling/agents/git.toml`](../../../.config/tooling/agents/git.toml), and related `.config/tooling/agents/{profiles,team,git,score}.*` surfaces               | agent defaults, seat model, git guardrails        | `keep + absorb`                  | `collaboration-runtime`                   | profile contract and runtime checks                        | coordinator/seat capsule defaults         | 2-6  | binds multi-agent behavior into kernel           |
| MCP assembly truth                  | [`.config/tooling/mcp/assembly.toml`](../../../.config/tooling/mcp/assembly.toml), [`.config/tooling/mcp/catalog.toml`](../../../.config/tooling/mcp/catalog.toml), [`.config/tooling/mcp/runtime.toml`](../../../.config/tooling/mcp/runtime.toml), [`.config/tooling/mcp/targets.toml`](../../../.config/tooling/mcp/targets.toml)                         | MCP capability/provider/profile truth             | `keep + absorb`                  | `mcp-assembly`                            | validate-assembly, doctor, smoke, render-contract          | rendered client configs, assembly graph   | 2    | primary MCP truth stays here                     |
| MCP materializations and local AI   | [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.json`](../../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.json), [`mcp.example.json`](../../../tools/mcp/mcp.example.json), other `tools/mcp/*.example.json` files, [`.ai/mcp/mcp.json`](../../../.ai/mcp/mcp.json), and [`.aiassistant/`](../../../.aiassistant/) | packaged materializations and local projections   | `generate only`                  | `mcp-assembly`                            | render/install/smoke/doctor loops                          | disposable local client configs           | 4    | generated; never hand-edited authority           |
| Execution boundary                  | [`.config/tooling/repo/execution_boundary.toml`](../../../.config/tooling/repo/execution_boundary.toml), runtime boundary docs and checks                                                                                                                                                                                                                    | Docker-first runtime constraint and perimeter     | `keep + absorb`                  | `runtime-shells`                          | execution-boundary and runtime-readiness checks            | runtime shell bindings                    | 2-5  | remains hard boundary invariant                  |
| Tool-stack registry and compose set | [`.config/tooling/repo/tool_stack_registry.toml`](../../../.config/tooling/repo/tool_stack_registry.toml), [`tools/README.md`](../../../tools/README.md), launcher wrappers                                                                                                                                                                                  | runtime shell inventory and launch semantics      | `keep + absorb`                  | `runtime-shells`                          | tool-stack drift, tools-state, launcher coverage           | runtime shell capsules                    | 3-5  | all 17 stacks map here                           |
| Autonomy and agentic runtime stacks | [`tools/autonomy/README.md`](../../../tools/autonomy/README.md), [`tools/agentic/README.md`](../../../tools/agentic/README.md), related management scripts                                                                                                                                                                                                   | runtime foundations for autonomous execution      | `keep + absorb + retire residue` | `runtime-shells`, `collaboration-runtime` | runtime doctor, readiness, boundary                        | runtime capability bindings               | 3-7  | retire legacy-only residues inside agentic stack |

### Proof, Projection, And Realization Surfaces

| Mechanism family                   | Current owner/control surface                                                                                                                                        | Semantic role now                             | Disposition                   | Target claim cluster                                                    | Target proof set                                      | Target projection                              | Wave | Notes / sunset                                     |
| ---------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------- | ----------------------------- | ----------------------------------------------------------------------- | ----------------------------------------------------- | ---------------------------------------------- | ---- | -------------------------------------------------- |
| Check script fabric                | [`scripts/README.md`](../../../scripts/README.md) (`scripts/checks/*`)                                                                                               | fine-grained proof leaves and contract checks | `keep + absorb`               | `proof-fabric`                                                          | existing checks grouped into proof closures           | proof capsules                                 | 3    | leaves attach to claims, not free-float            |
| Run orchestrators                  | [`scripts/README.md`](../../../scripts/README.md) (`scripts/run/*`), including `run_policy`, doc bundles, drills, cutover flows                                      | proof orchestration and bundled acceptance    | `keep + absorb`               | `proof-fabric`                                                          | bundle-level smoke and policy runs                    | proof-set routing graph                        | 3    | universal gate resolves to these bundles           |
| Test suites                        | [`testing-strategy.md`](../../guides/reference/testing-strategy.md), [`scripts/run/run_tests.py`](../../../scripts/run/run_tests.py), and proof-lane runners         | executable validation of code and policy      | `keep + absorb`               | `proof-fabric`                                                          | unit/integration/smoke lanes                          | proof-set membership maps                      | 3    | deterministic proof closure required               |
| Sync and generator fabric          | [`scripts/README.md`](../../../scripts/README.md) (`scripts/sync/*`, `scripts/generate/*`, `scripts/docs/*`)                                                         | projection leaves and derived materialization | `keep + absorb`               | `proof-fabric`, `docos-governance`, `repoos-governance`, `mcp-assembly` | drift checks, generated-view validation               | graph, counts, examples, inventories, catalogs | 4    | every projection must declare provenance           |
| Runbook registry                   | [docs/guides/reference/runbook-registry.md](../../guides/reference/runbook-registry.md) plus sync sources                                                            | command SSOT and invocation authority         | `keep + absorb`               | `proof-fabric`                                                          | CLI inventory sync and command validation             | command capsules and resolver hints            | 3-4  | single command registry, no duplicate cheat sheets |
| Generated documentation views      | [`docs/_generated/quality_tooling_inventory.md`](../../_generated/quality_tooling_inventory.md), generated summaries, dashboards                                     | disposable operator-facing views              | `generate only`               | `docos-governance`, `repoos-governance`, `proof-fabric`                 | generated-view checks and drift gates                 | summaries, inventories, scorecards             | 4-7  | delete hand-maintained duplicates                  |
| Quality tooling inventory          | [docs/\_generated/quality_tooling_inventory.md](../../_generated/quality_tooling_inventory.md)                                                                       | repository proof-fabric inventory projection  | `generate only`               | `proof-fabric`                                                          | quality inventory validation                          | proof topology snapshots                       | 4    | high-value projection, not canonical source        |
| Evidence and reports state         | `var/evidence/`, `var/reports/`, `var/artifacts/`, `var/tools/`, `var/tmp/`, `var/cache/`                                                                            | runtime evidence, reports, state, and caches  | `keep as state`               | `proof-fabric`, `opportunity-evolution`, `collaboration-runtime`        | evidence path/default and var-layout                  | proof capsules, telemetry summaries            | 6    | state only; never semantic owner                   |
| Repo tooling host for migration    | [`packages/di-effect-tooling/src/di_effect_tooling/repo/__init__.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/repo/__init__.py)                    | current host for resolver, policy loading     | `keep + absorb + split later` | `repoos-governance`, `kernel-governance`                                | unit tests for repo tooling and ontology views        | graph compiler and resolver host               | 1-5  | temporary host, not final architecture             |
| Capability assemblies and examples | [`packages/`](../../../packages/) (`di-effect-*`), [`examples/`](../../../examples/README.md), [`resources/`](../../../resources/README.md), architecture narratives | repository realization landscape              | `keep + absorb`               | `capability-landscape`                                                  | package isolation, dependency, layout, example checks | package topology and architecture views        | 3-5  | all 31 packages attach via capability claims       |

### Evolution, History, And Retirement

| Mechanism family                 | Current owner/control surface                                                                                                                                                                                                           | Semantic role now                                | Disposition                | Target claim cluster                      | Target proof set                                   | Target projection                           | Wave | Notes / sunset                            |
| -------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------ | -------------------------- | ----------------------------------------- | -------------------------------------------------- | ------------------------------------------- | ---- | ----------------------------------------- |
| Opportunity discovery loops      | [`discover_skill_opportunities.py`](../../../scripts/maintenance/discover_skill_opportunities.py), [`sync_refactor_opportunity_tasks.py`](../../../scripts/maintenance/sync_refactor_opportunity_tasks.py), and tuner/report generators | telemetry-driven opportunity and task suggestion | `keep + absorb + refactor` | `opportunity-evolution`                   | discovery accuracy and no-direct-provider-coupling | compression proposals, opportunity capsules | 5-9  | must detach from legacy event assumptions |
| Handoff/state projection helpers | handoff recovery generators, state projection helpers, routing-signal generators                                                                                                                                                        | recovery, routing, and structured transfer       | `keep + absorb`            | `collaboration-runtime`, `openspec-truth` | handoff-recovery and routing-signal checks         | handoff capsules, projection contracts      | 4-6  | becomes standard kernel service layer     |
| Deprecated baseline docs         | deprecated control-plane baselines and transitional guides outside archive roots                                                                                                                                                        | migration traceability with outdated semantics   | `retire or archive`        | `historical-memory`                       | redirects, orphan, deprecation-marker checks       | archive index and redirect map              | 7-8  | remove active-authority ambiguity         |
| OpenSpec archived changes        | [`openspec/changes/archive/`](../../../openspec/changes/archive/README.md)                                                                                                                                                              | immutable historical change memory               | `keep as read-only memory` | `historical-memory`                       | archive layout and integrity checks                | archive lookup projections                  | 8    | not active input for new design           |

---

## RepoOS And Other Existing Mechanisms: Subsumption Verdict

### RepoOS

RepoOS is not replaced by the kernel. It is absorbed as the repository-wide rule and projection
compiler under `repoos-governance`.

Concretely:

1. [`.config/tooling/repo/meta/README.md`](../../../.config/tooling/repo/meta/README.md) remains the repo-wide ontology input surface.
1. [`package_metadata.toml`](../../../.config/tooling/repo/package_metadata.toml), [`doc_naming.toml`](../../../.config/tooling/repo/doc_naming.toml), and the broader `.config/tooling/repo/*.toml` family remain the rule/control input family.
1. `di_effect_tooling.repo.*` remains the temporary compiler/runtime host while the kernel is
   installed.

1. The claim kernel becomes the upper semantic resolver that binds RepoOS, DocOS, OpenSpec,
   work-control, and proof closures into one graph.

Therefore the kernel is a strict supersystem, not a competing subsystem.

### DocOS

DocOS remains the docs-domain control plane. It is not flattened into RepoOS or the kernel.

### OpenSpec

OpenSpec remains the sole live behavior and change truth. The kernel resolves and binds it; it does
not re-author it.

### Work Control

YouTrack and GitLab remain provider surfaces. The kernel resolves ownership and proof closure above
them, while provider lock keeps executable truth singular.

---

## Reusability Boundary

The final design is reusable across projects at the level of:

1. claim/authority/proof/projection/exception/transition semantics
1. capsule and lease model
1. universal gate and non-drift laws
1. owner-truth preservation and derived-only rules

This repository-specific specialization lives only in profile bindings:

1. local owner roots
1. local proof leaves
1. local projection leaves
1. local provider adapters
1. local runtime shells

That is the reuse boundary that keeps the kernel abstract, stable, and portable while keeping the
profile concrete and executable.

---

## Immediate Convergence Route After This Blueprint

1. Install [`system/charter.md`](../../../system/charter.md),
   [`system/kernel.schema.json`](../../../system/kernel.schema.json),
   [`system/profile.toml`](../../../system/profile.toml), and
   [`system/exceptions.toml`](../../../system/exceptions.toml).

1. Compile the first graph from these already-local owner surfaces:
   `openspec-truth`, `docos-governance`, `repoos-governance`, and `work-control`.

1. Attach proof closures for OpenSpec validation, DocOS registry, RepoOS ontology, provider lock,
   and execution boundary.

1. Generate the first capsules:
   `boot`, `claim`, `task`, and `proof`.

1. Move local coordination from transcript replay to lease plus capsule handoff.
1. Demote or retire duplicate route summaries, duplicate inventories, and waiver residue.

No code-first destructive refactor should begin before those kernel files and the first claim graph
exist.

---

## Acceptance Bar For "No Omissions"

This convergence map is only considered complete when all of the following are true:

1. Every active top-level root is bound to at least one claim cluster.
1. Every major mechanism family in this document has a `keep`, `absorb`, `generate`, or `retire`
   classification.

1. No active subsystem can still claim to be an unmodeled extra control plane.
1. RepoOS, DocOS, OpenSpec, work-control, MCP, proof fabric, runtime shells, and opportunity
   evolution all resolve into one graph without semantic duplication.

1. Any new mechanism introduced later must add one new row here or to its approved successor
   document before merge.

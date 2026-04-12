# BP-026: Tao System Full Landing Plan and Batch Fracture Program

- **Status**: Active
- **Last Updated**: 2026-04-12
- **Reference map**: [Blueprint Index](README.md)
- **Depends on**:
  - [system/tao.md](../../../system/tao.md)
  - [ADR-039](../../adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md)
  - [ADR-041](../../adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md)
  - [DEC-009](../../dec/accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md)
  - [OpenSpec change workflow](../../../openspec/changes/README.md)
  - [Cross-Dialog Continuity Protocol](../../planning/cutover/co-002-cross-dialog-continuity-protocol.md)

## Purpose

Provide one complete landing plan for the repository after the kernel reset.

This document exists because the repository now has two simultaneous needs:

1. it must finish the `tao system` landing as the self-hosting governance rail,
1. it must keep the `di-effect` capability rail evolving without losing expression power, and
1. it must stop expanding local WIP entropy while doing so.

This blueprint is therefore both:

1. the full semantic landing plan for the target system, and
1. the immediate execution program for converging the current oversized `task/kernel-convergence`
   batch into closeout-capable slices.

<<<<<<< HEAD
______________________________________________________________________

## Executive Summary

The correct target is not a pile of parallel mechanisms.

The correct target is one irreducible kernel:

`tao -> subject -> contract -> ir -> transition -> inscription -> chronicle -> evolve`

with:

1. one kernel,
1. two derived rails,
1. one judged fact stream,
1. one owner per subject,
1. one active change lifecycle,
1. one local mutation substrate, and
1. continuous self-repair driven by proof and chronicle evidence.

The repository should not add new semantic centers to solve drift.
It should remove them.

That means:

- `tao` stays the source and absorbs `charter` semantics.
- `OpenSpec` remains the only normative change lifecycle.
- `ADR` owns durable architecture and package ontology.
- `DEC` owns durable tooling, collaboration, and projection policy.
- `Chronicle` remains the only judged execution truth stream.
- `git worktree` remains the canonical local parallel mutation substrate.
- `GitLab` remains the remote projection, review, CI, and rebuild surface.
- `Temporal` remains the durable transition executor.
- repo-owned canonical PostgreSQL runs in Docker when it belongs to a governed local runtime stack.
- `YouTrack`, fixed seats, generated boards, and parallel policy dialects remain residue only.

The main execution priority is not to keep adding local refactors inside one giant branch.
The main execution priority is to reduce semantic closure risk:

1. freeze the current oversized batch,
1. fracture it into proofable semantic slices,
1. rebind those slices to one active program-level OpenSpec change,
1. harden left-shifted gates, and only then
1. continue package, docs, and workflow convergence.

______________________________________________________________________

## First-Principles Judgment

### What must remain irreducible

Only four semantic anchors are irreducible:

1. `tao`: source of judgment, compression, and boundary.
1. `subject`: the thing being governed.
1. `transition`: the governed movement over one or more subjects.
1. `chronicle`: the judged record of what actually happened.

Everything else is grammar, shell, or projection.

### What is derived, not fundamental

These terms are still useful, but they are not peer truth centers:

| Term           | Role                                                 | Why it exists                                                   |
| -------------- | ---------------------------------------------------- | --------------------------------------------------------------- |
| `constitution` | rules derived from `tao`                             | keeps `tao` executable without splitting it into another entity |
| `method`       | governed verbs and stage order                       | defines how change is executed                                  |
| `pivot`        | routing hinge from path/intent to subject closure    | makes resolution deterministic                                  |
| `contract`     | machine-readable obligation boundary                 | makes subject meaning portable                                  |
| `ir`           | normalized intermediate representation               | makes transitions and proofs composable                         |
| `inscription`  | marked artifact emitted by governed transition       | binds execution to concrete refs                                |
| `proof`        | executable judgment closure                          | decides whether change stayed inside the kernel                 |
| `deep`         | unmanaged or recovery depth outside governed closure | measures escape distance                                        |
| `projection`   | disposable views and reports                         | should never become truth                                       |

### Why there is no separate `charter.md`

`charter` is derived constitution, not a second source.

Therefore:

- if a rule is truly repository-constitutional, it belongs in `tao`;
- if a rule is not constitutional, it belongs in ADR, DEC, OpenSpec, or guide surfaces;
- a separate `charter.md` is justified only if the repository gains a genuinely independent
  governance boundary that cannot remain derived from `tao`.

Under the current model, adding `charter.md` would increase ontology count without adding meaning.
That violates the kernel.

______________________________________________________________________

## One Kernel, Two Rails

The repository is dual-rail, but not dual-kernel.

### Rail A: system rail

The self-hosting repository system.
It owns governance, collaboration, proof, docs, package policy, runtime policy, and execution
continuity.

### Rail B: capability rail

The `di-effect` business and technical capability system.
It owns the actual business-facing and technical capability subjects.

### Shared substrate

Both rails consume the same shared substrate:

- kernel semantics,
- compatibility and utility foundation,
- contracts and IR,
- invocation surfaces,
- adapters,
- proof helpers.

The shared substrate is not a third rail and not a third truth center.
It exists only because both rails need the same lower shells.

______________________________________________________________________

## Normative Axis and Evidentiary Axis

A major source of drift in the repo has been mixing "what should govern" with "what happened".
These must stay distinct.

### Normative axis

This axis decides what is allowed and what must exist.

1. `tao`
1. `ADR`
1. `DEC`
1. `OpenSpec specs`
1. `OpenSpec changes`
1. guides and runbooks

### Evidentiary axis

This axis records whether execution actually matched the normative axis.

1. proof execution
1. `chronicle`
1. derived projections, ledgers, dashboards, and reports

### Rule when they disagree

If the normative axis and evidentiary axis disagree:

1. `chronicle` wins about what actually happened,
1. the normative source wins about what should have happened, and
1. the disagreement itself becomes a governed defect that must be compacted, not hand-waved.

This is how the system avoids both fiction and chaos.

______________________________________________________________________

## Artifact Ladder

### `spec`, `ADR`, and `DEC`

Use the smallest authoritative surface that matches the change.

| Surface          | Owns                                                                               | Use when                                                               |
| ---------------- | ---------------------------------------------------------------------------------- | ---------------------------------------------------------------------- |
| `spec`           | live subject behavior, acceptance semantics, contracts                             | changing what the system does                                          |
| `ADR`            | durable architecture, kernel invariants, package ontology, runtime boundaries      | changing how the system is fundamentally structured                    |
| `DEC`            | tooling, collaboration, projection, operational policy under accepted architecture | architecture stands, but execution policy still needs a durable ruling |
| guide or runbook | how to execute accepted truth                                                      | no new durable decision is needed                                      |

### Escalation chain

1. start with `spec` when changing live behavior or acceptance;
1. escalate to `ADR` when the change alters kernel invariants, ownership boundaries, package
   ontology, or runtime truth;
1. use `DEC` when the architecture already stands but collaboration, tooling, or projection policy
   still needs a durable decision.

### Conversion chain

A well-formed repository change usually moves through this chain:

`tao -> adr/dec/spec -> openspec change -> implementation -> proof -> chronicle -> compaction`

Not every change needs every artifact.
But every durable change must be explainable by this ladder.

______________________________________________________________________

## Meta Thinking, Without Ontology Inflation

The repository does need `meta thinking`.
But `meta thinking` should not be implemented as a mystical extra center.
It should be implemented as a governed reflection loop over chronicle and proof.

### The correct three loops

#### 1. Execution loop

`tao -> pivot -> openspec -> inscription -> proof -> chronicle`

This loop governs normal change execution.

#### 2. Evolution loop

`chronicle -> deep analysis -> new openspec/dec/adr -> inscription -> proof`

This loop turns repeated failure, duplication, drift, and late detection into explicit compaction and
repair work.

#### 3. Constitutional loop

`chronicle history -> repeated pattern judgment -> tao refinement`

This loop is intentionally slow.
It exists only when repeated evidence proves that the current constitution itself is too weak,
ambiguous, or expensive.

### Why there is no need for infinite ontology such as `meta-meta-meta`

Higher-order reflection exists, but it does not require endlessly adding entities.

Anything above the third loop is just one of these three loops operating on a longer time horizon or
wider evidence base.

So the elegant answer is:

- yes, higher-order reflection exists;
- no, it should not become a new pile of nouns;
- the kernel remains the same;
- only the observation window, trigger threshold, and affected layer change.

This is the repository version of:

`one gives rise to two, two gives rise to three, three gives rise to the ten thousand things`

without turning the ten thousand things into ten thousand new truth centers.

______________________________________________________________________

## Tooling Selection From First Principles

### Keep as canonical

These tools already fit the kernel and should remain the mainline:

| Tool                         | Role                                            | Why it fits                                                           |
| ---------------------------- | ----------------------------------------------- | --------------------------------------------------------------------- |
| `OpenSpec`                   | normative change lifecycle                      | official lifecycle, capability deltas, minimal extra ontology         |
| `Temporal`                   | durable transition executor                     | transition semantics already exist; no need for a second orchestrator |
| `git worktree`               | local parallel mutation substrate               | preserves local-first human + agent collaboration                     |
| `GitLab`                     | remote projection and rebuild plane             | review, CI, merge, remote rebuild without becoming local truth        |
| `Docker Compose`             | canonical local runtime substrate               | makes repo-owned services reproducible                                |
| PostgreSQL in Docker         | canonical local persistence for governed stacks | satisfies Docker-first without split runtime authority                |
| `ruff`                       | fast static hygiene                             | low friction, strong early enforcement                                |
| `pytest`                     | behavioral proof                                | canonical Python proof surface                                        |
| `mdformat`                   | markdown normalization                          | removes doc drift at write time                                       |
| `deptry`                     | dependency hygiene                              | finds stale or undeclared Python deps                                 |
| `import-linter` plus `grimp` | architecture boundary enforcement               | turns package boundaries into proof                                   |

### Add next, because the repo still lacks strong compaction pressure

| Tool                                                | Role                                       | Why it should be added                                                        |
| --------------------------------------------------- | ------------------------------------------ | ----------------------------------------------------------------------------- |
| `jscpd` or equivalent duplication detector          | repeated-code and repeated-prose detection | the repo still tolerates duplicate implementations and duplicate explanations |
| focused semantic grep gates                         | residue and terminology eradication        | useful during destructive migration waves                                     |
| schema-first config validation already used in repo | config hardening                           | prevents late config failures                                                 |

### Do not promote to kernel centers

These may be useful in some contexts, but they should not become new semantic centers here:

| Candidate           | Why not                                                                                                          |
| ------------------- | ---------------------------------------------------------------------------------------------------------------- |
| `YouTrack`          | unnecessary second task authority                                                                                |
| fixed seat ontology | historical collaboration residue, not first principle                                                            |
| `EventStoreDB`      | duplicates the chronicle/event center without solving subject ownership                                          |
| `OPA`               | creates a second policy language and policy center                                                               |
| `CUE`               | adds another schema and evaluation dialect where TOML plus JSON Schema plus Python checks already cover the need |

The test is simple:

if a tool adds a second center for policy, truth, or lifecycle, it is probably wrong for this repo.

### Docker-first answer for PostgreSQL

The rule is:

- if PostgreSQL is part of a canonical repo-owned local runtime stack, it belongs in Docker;
- if a developer runs a personal scratch PostgreSQL unrelated to governed local runtime, that is not
  a canonical repo surface and does not define repository policy.

So the canonical answer is yes: governed PostgreSQL belongs in Docker.

______________________________________________________________________

## Package Topology Target

Package topology must follow kernel ownership, not historical accidents.

### Derived package array

The accepted target package ontology is:

#### Shared track

- `di-effect-core`: pure kernel semantics only
- `di-effect-compat`: compatibility boundary only
- `di-effect-stdlib`: generic utility substrate
- `di-effect-contracts`: provider-neutral declarations, schemas, manifests, registries
- `di-effect-surface`: shared invocation surfaces
- `di-effect-adapters`: provider-specific bindings and backend integrations
- `di-effect-test`: shared proof helpers

#### System rail

- `di-effect-governance`: repo governance semantics, subject/transition/chronicle meaning
- `di-effect-cli`: local human and agent repository interaction shell
- `di-effect-tooling`: operations, generation, packaging, docsops, quality automation

#### Capability rail

- `di-effect-ai`
- `di-effect-data`
- `di-effect-orchestration`
- `di-effect-observability`
- `di-effect-security`

### Unique-owner rule

Every recurring concern must have exactly one canonical owner.

That includes, at minimum:

- graph substrate,
- graph contracts,
- path normalization,
- runtime locator resolution,
- transition capsule continuity,
- chronicle projection,
- command kernel,
- package metadata truth,
- docs topic ownership,
- config layout rules.

### Example: `graph` and `core`

The question is not "does `core` already have graph code".
The question is "what kind of graph is it".

The correct split is:

- generic graph algorithms and data utilities belong in shared substrate, usually `di-effect-stdlib`;
- graph-shaped contracts or interchange types belong in `di-effect-contracts`;
- kernel-specific dependency graph semantics belong in `di-effect-core` only if they are truly part
  of kernel meaning;
- any duplicate graph helpers outside those owners are residue and should be erased.

If two packages both own the same kind of graph logic, the repo is still violating SSOT and DRY.

______________________________________________________________________

## What This Plan Must Eliminate

This plan is only successful if it removes the following failure modes at the root:

1. repeated implementation of the same core capability in multiple packages,
1. repeated explanation of the same concept across many docs,
1. weak early-stage constraints that allow divergence until review or later,
1. planning that fails to force reuse and owner resolution before implementation,
1. workflow islands that can only be reconciled by human memory,
1. batch growth that destroys semantic closure and makes proof impossible.

The repository should behave as if redundant shapes had never been allowed to stabilize.

______________________________________________________________________

## Full Landing Program

### Phase 0: Freeze and fracture the current oversized batch

This is the immediate priority.

The current `task/kernel-convergence` worktree already carries a very large staged set.
Continuing to expand scope inside that batch is incorrect.

#### Objective

Convert one ambiguous mega-batch into closeout-capable semantic batches.

#### Required slices

At minimum, split along these axes:

1. MCP and command-surface convergence,
1. chronicle and transition runtime substrate,
1. handoff and continuity projection surfaces,
1. config and environment layout convergence,
1. Docker and runtime policy convergence,
1. OpenSpec and ADR/DEC alignment,
1. package topology and dependency boundary convergence,
1. docs compaction and topic-owner consolidation.

#### Proof requirement

Each slice must have:

- one explainable scope,
- one validation closure,
- one explicit artifact trail,
- one precise staging boundary.

### Phase 1: Finish front-loaded hygiene and environment hardening

The repository still needs stronger preconditions before deeper convergence continues.

#### Hard requirements

- UTF-8 only
- BOM zero tolerance
- newline normalization
- Python `snake_case`
- `mdformat` in the active proof path
- removal of `uv.lock` residue from canonical workflow
- reproducible local bootstrap without machine-specific missing tools
- package deployment contract checks left-shifted

#### Result

A new collaborator or new chat session should be able to converge the workspace without hidden
machine state.

### Phase 2: Rebind branch scope to one active program-level OpenSpec change

Current branch scope is broader than the active change folders.
That is unsafe.

#### Objective

One branch should map to one explicit program change or to a clearly defined stack of tightly related
changes.

#### Rule

If branch scope cannot be explained by one active change program, the branch is not ready for more
implementation.

### Phase 3: Turn advisory governance into blocking governance

Observe-only gates are useful for discovery, but not enough for kernel landing.

#### Left-shift targets

- package boundary violations
- duplicate owner surfaces
- legacy terminology residue
- non-canonical config layout
- markdown drift
- BOM and encoding drift
- deployment contract drift
- OpenSpec completeness and routing drift

#### Rule

Repeated failures must move earlier until they are prevented by construction or by changed-scope
proof.

### Phase 4: Converge package topology destructively

This is the main structural refactor.

#### Required moves

- extract shared substrate out of overloaded hosts,
- reduce junk-drawer package scope,
- erase thin wrapper packages that add no semantics,
- converge helper duplication on one owner,
- enforce import direction through proof tooling,
- fold staging shells when their residue is fully absorbed.

#### Success signal

The repo package tree becomes MECE enough that a new file has one obvious home.

### Phase 5: Converge docs by topic ownership, not by file count

The goal is not fewer docs by itself.
The goal is one owner per topic and zero parallel explanations.

#### Required moves

- assign one canonical owner doc for each topic,
- archive or delete repeated explanation docs,
- convert repeated wording into generated projections where appropriate,
- keep indexes as maps, not second explanations,
- force doc changes through `mdformat` and registry checks.

#### Success signal

A topic can be reconstructed by reading the canonical owner doc plus generated index links, not by
searching the repo for similar prose.

### Phase 6: Finish workflow and runtime convergence

#### Required moves

- keep `git worktree` as the only tracked local mutation substrate,
- keep `GitLab` as projection only,
- retire `YouTrack` from active flow,
- remove fixed seat semantics from active contracts,
- converge handoff, checkpoint, registry, and chronicle continuity on one transition capsule,
- keep Temporal as the durable transition executor,
- keep governed local runtime services Docker-first.

#### Success signal

The collaboration runtime can be reconstructed from worktree state, OpenSpec state, chronicle, and
continuity capsules without hidden provider state.

### Phase 7: Install the self-repair loop as a permanent repository function

This is the actual `meta thinking` landing.

#### Inputs

- chronicle patterns,
- proof failures,
- duplication detections,
- architecture boundary violations,
- late-stage failure clusters,
- repeated waivers and exception expiry.

#### Outputs

- compaction changes,
- new or tightened proof rules,
- owner-map corrections,
- package fold or extraction proposals,
- `tao` refinements only when lower layers cannot solve the pattern.

#### Success signal

The repository gets structurally simpler as it evolves, not structurally noisier.

______________________________________________________________________

## Why Current Pre-Work Is More Urgent Than More Local Refactor

The user-level concern is valid: the main task is full `tao system` landing, not local cleanup for
its own sake.

But the current risk profile changes the execution order.

When one worktree already contains a very large staged batch:

- proof scope becomes unclear,
- OpenSpec binding becomes weak,
- merge and archive risk become very high,
- human review becomes lossy,
- hidden regressions become more likely,
- and the branch stops being a reliable semantic unit.

That makes continued refactoring inside the same unsliced batch a direct threat to the main task.

So batch fracture and precondition hardening are not side quests.
They are prerequisites for landing the kernel correctly.

______________________________________________________________________

## Continuity, Long Sessions, and History Loss

The current JetBrains AI Chat plus underlying agent model does not provide an independent fully
privileged autonomous background operator outside the chat session.

Therefore the repository must externalize continuity into tracked artifacts, not hidden chat memory.

### What must be externalized

- active OpenSpec change state,
- blueprint and ADR/DEC updates,
- proof outputs,
- checkpoint JSON,
- handoff markdown and JSON,
- transition capsule continuity,
- chronicle facts,
- exact next action.

### Correct closeout rhythm

After each semantic batch:

1. run the batch proof closure,
1. update the governing artifacts,
1. create or refresh checkpoint and handoff records,
1. precisely stage only the batch scope,
1. then continue to the next batch.

Do not wait for a huge end-of-session closeout.
That loses continuity and increases replay cost.

### Recovery rule after chat history loss

A new session should be able to recover by reading, in order:

1. `system/tao.md`,
1. this blueprint,
1. active ADR and DEC deltas,
1. active OpenSpec change folders,
1. latest checkpoint and handoff artifacts,
1. current worktree Git state,
1. latest chronicle and proof outputs.

If that chain is insufficient, the repository still depends too much on hidden chat memory.

______________________________________________________________________

## Acceptance Criteria

This blueprint is only considered landed when all of the following are true:

1. every active subject resolves to one canonical owner surface,
1. every durable change can be mapped to `tao`, `ADR` or `DEC`, `spec`, proof, and chronicle,
1. `YouTrack` and fixed seats no longer define active workflow semantics,
1. canonical local runtime services are Docker-first, including governed PostgreSQL,
1. duplicate code and duplicate prose trend downward under automated pressure,
1. package boundaries are enforced by proof tooling rather than by taste,
1. docs become topic-owned and indexes stop duplicating explanations,
1. worktree scope can be reconstructed without hidden chat history,
1. repeated late failures are moved earlier or explicitly justified as inherently late,
1. the repository becomes easier to change as it becomes more powerful.

______________________________________________________________________

## Immediate Execution Order

For the current worktree, the next strict order is:

1. stop widening the current semantic batch,
1. produce and agree the fracture plan for the existing staged scope,
1. bind the branch to one program-level OpenSpec change,
1. harden blocking gates for encoding, markdown, boundaries, and residue,
1. finish high-value convergence targets such as oversized config and tooling modules,
1. continue destructive package and docs compaction in proofable slices,
1. keep updating continuity artifacts so the work survives chat loss.

This is the shortest path to the full landing.
Any attempt to skip these steps will create another round of parallel surfaces and cleanup debt.

______________________________________________________________________
||||||| cdf0a5b61
=======
---

## Executive Summary

The correct target is not a pile of parallel mechanisms.

The correct target is one irreducible kernel:

`tao -> subject -> contract -> ir -> transition -> inscription -> chronicle -> evolve`

with:

1. one kernel,
1. two derived rails,
1. one judged fact stream,
1. one owner per subject,
1. one active change lifecycle,
1. one local mutation substrate, and
1. continuous self-repair driven by proof and chronicle evidence.

The repository should not add new semantic centers to solve drift.
It should remove them.

That means:

- `tao` stays the source and absorbs `charter` semantics.
- `OpenSpec` remains the only normative change lifecycle.
- `ADR` owns durable architecture and package ontology.
- `DEC` owns durable tooling, collaboration, and projection policy.
- `Chronicle` remains the only judged execution truth stream.
- `git worktree` remains the canonical local parallel mutation substrate.
- `GitLab` remains the remote projection, review, CI, and rebuild surface.
- `Temporal` remains the durable transition executor.
- repo-owned canonical PostgreSQL runs in Docker when it belongs to a governed local runtime stack.
- `YouTrack`, fixed seats, generated boards, and parallel policy dialects remain residue only.

The main execution priority is not to keep adding local refactors inside one giant branch.
The main execution priority is to reduce semantic closure risk:

1. freeze the current oversized batch,
1. fracture it into proofable semantic slices,
1. rebind those slices to one active program-level OpenSpec change,
1. harden left-shifted gates, and only then
1. continue package, docs, and workflow convergence.

---

## First-Principles Judgment

### What must remain irreducible

Only four semantic anchors are irreducible:

1. `tao`: source of judgment, compression, and boundary.
1. `subject`: the thing being governed.
1. `transition`: the governed movement over one or more subjects.
1. `chronicle`: the judged record of what actually happened.

Everything else is grammar, shell, or projection.

### What is derived, not fundamental

These terms are still useful, but they are not peer truth centers:

| Term           | Role                                                 | Why it exists                                                   |
| -------------- | ---------------------------------------------------- | --------------------------------------------------------------- |
| `constitution` | rules derived from `tao`                             | keeps `tao` executable without splitting it into another entity |
| `method`       | governed verbs and stage order                       | defines how change is executed                                  |
| `pivot`        | routing hinge from path/intent to subject closure    | makes resolution deterministic                                  |
| `contract`     | machine-readable obligation boundary                 | makes subject meaning portable                                  |
| `ir`           | normalized intermediate representation               | makes transitions and proofs composable                         |
| `inscription`  | marked artifact emitted by governed transition       | binds execution to concrete refs                                |
| `proof`        | executable judgment closure                          | decides whether change stayed inside the kernel                 |
| `deep`         | unmanaged or recovery depth outside governed closure | measures escape distance                                        |
| `projection`   | disposable views and reports                         | should never become truth                                       |

### Why there is no separate `charter.md`

`charter` is derived constitution, not a second source.

Therefore:

- if a rule is truly repository-constitutional, it belongs in `tao`;
- if a rule is not constitutional, it belongs in ADR, DEC, OpenSpec, or guide surfaces;
- a separate `charter.md` is justified only if the repository gains a genuinely independent
  governance boundary that cannot remain derived from `tao`.

Under the current model, adding `charter.md` would increase ontology count without adding meaning.
That violates the kernel.

---

## One Kernel, Two Rails

The repository is dual-rail, but not dual-kernel.

### Rail A: system rail

The self-hosting repository system.
It owns governance, collaboration, proof, docs, package policy, runtime policy, and execution
continuity.

### Rail B: capability rail

The `di-effect` business and technical capability system.
It owns the actual business-facing and technical capability subjects.

### Shared substrate

Both rails consume the same shared substrate:

- kernel semantics,
- compatibility and utility foundation,
- contracts and IR,
- invocation surfaces,
- adapters,
- proof helpers.

The shared substrate is not a third rail and not a third truth center.
It exists only because both rails need the same lower shells.

---

## Normative Axis and Evidentiary Axis

A major source of drift in the repo has been mixing "what should govern" with "what happened".
These must stay distinct.

### Normative axis

This axis decides what is allowed and what must exist.

1. `tao`
1. `ADR`
1. `DEC`
1. `OpenSpec specs`
1. `OpenSpec changes`
1. guides and runbooks

### Evidentiary axis

This axis records whether execution actually matched the normative axis.

1. proof execution
1. `chronicle`
1. derived projections, ledgers, dashboards, and reports

### Rule when they disagree

If the normative axis and evidentiary axis disagree:

1. `chronicle` wins about what actually happened,
1. the normative source wins about what should have happened, and
1. the disagreement itself becomes a governed defect that must be compacted, not hand-waved.

This is how the system avoids both fiction and chaos.

---

## Artifact Ladder

### `spec`, `ADR`, and `DEC`

Use the smallest authoritative surface that matches the change.

| Surface          | Owns                                                                               | Use when                                                               |
| ---------------- | ---------------------------------------------------------------------------------- | ---------------------------------------------------------------------- |
| `spec`           | live subject behavior, acceptance semantics, contracts                             | changing what the system does                                          |
| `ADR`            | durable architecture, kernel invariants, package ontology, runtime boundaries      | changing how the system is fundamentally structured                    |
| `DEC`            | tooling, collaboration, projection, operational policy under accepted architecture | architecture stands, but execution policy still needs a durable ruling |
| guide or runbook | how to execute accepted truth                                                      | no new durable decision is needed                                      |

### Escalation chain

1. start with `spec` when changing live behavior or acceptance;
1. escalate to `ADR` when the change alters kernel invariants, ownership boundaries, package
   ontology, or runtime truth;
1. use `DEC` when the architecture already stands but collaboration, tooling, or projection policy
   still needs a durable decision.

### Conversion chain

A well-formed repository change usually moves through this chain:

`tao -> adr/dec/spec -> openspec change -> implementation -> proof -> chronicle -> compaction`

Not every change needs every artifact.
But every durable change must be explainable by this ladder.

---

## Meta Thinking, Without Ontology Inflation

The repository does need `meta thinking`.
But `meta thinking` should not be implemented as a mystical extra center.
It should be implemented as a governed reflection loop over chronicle and proof.

### The correct three loops

#### 1. Execution loop

`tao -> pivot -> openspec -> inscription -> proof -> chronicle`

This loop governs normal change execution.

#### 2. Evolution loop

`chronicle -> deep analysis -> new openspec/dec/adr -> inscription -> proof`

This loop turns repeated failure, duplication, drift, and late detection into explicit compaction and
repair work.

#### 3. Constitutional loop

`chronicle history -> repeated pattern judgment -> tao refinement`

This loop is intentionally slow.
It exists only when repeated evidence proves that the current constitution itself is too weak,
ambiguous, or expensive.

### Why there is no need for infinite ontology such as `meta-meta-meta`

Higher-order reflection exists, but it does not require endlessly adding entities.

Anything above the third loop is just one of these three loops operating on a longer time horizon or
wider evidence base.

So the elegant answer is:

- yes, higher-order reflection exists;
- no, it should not become a new pile of nouns;
- the kernel remains the same;
- only the observation window, trigger threshold, and affected layer change.

This is the repository version of:

`one gives rise to two, two gives rise to three, three gives rise to the ten thousand things`

without turning the ten thousand things into ten thousand new truth centers.

---

## Tooling Selection From First Principles

### Keep as canonical

These tools already fit the kernel and should remain the mainline:

| Tool                         | Role                                            | Why it fits                                                           |
| ---------------------------- | ----------------------------------------------- | --------------------------------------------------------------------- |
| `OpenSpec`                   | normative change lifecycle                      | official lifecycle, capability deltas, minimal extra ontology         |
| `Temporal`                   | durable transition executor                     | transition semantics already exist; no need for a second orchestrator |
| `git worktree`               | local parallel mutation substrate               | preserves local-first human + agent collaboration                     |
| `GitLab`                     | remote projection and rebuild plane             | review, CI, merge, remote rebuild without becoming local truth        |
| `Docker Compose`             | canonical local runtime substrate               | makes repo-owned services reproducible                                |
| PostgreSQL in Docker         | canonical local persistence for governed stacks | satisfies Docker-first without split runtime authority                |
| `ruff`                       | fast static hygiene                             | low friction, strong early enforcement                                |
| `pytest`                     | behavioral proof                                | canonical Python proof surface                                        |
| `mdformat`                   | markdown normalization                          | removes doc drift at write time                                       |
| `deptry`                     | dependency hygiene                              | finds stale or undeclared Python deps                                 |
| `import-linter` plus `grimp` | architecture boundary enforcement               | turns package boundaries into proof                                   |

### Add next, because the repo still lacks strong compaction pressure

| Tool                                                | Role                                       | Why it should be added                                                        |
| --------------------------------------------------- | ------------------------------------------ | ----------------------------------------------------------------------------- |
| `jscpd` or equivalent duplication detector          | repeated-code and repeated-prose detection | the repo still tolerates duplicate implementations and duplicate explanations |
| focused semantic grep gates                         | residue and terminology eradication        | useful during destructive migration waves                                     |
| schema-first config validation already used in repo | config hardening                           | prevents late config failures                                                 |

### Do not promote to kernel centers

These may be useful in some contexts, but they should not become new semantic centers here:

| Candidate           | Why not                                                                                                          |
| ------------------- | ---------------------------------------------------------------------------------------------------------------- |
| `YouTrack`          | unnecessary second task authority                                                                                |
| fixed seat ontology | historical collaboration residue, not first principle                                                            |
| `EventStoreDB`      | duplicates the chronicle/event center without solving subject ownership                                          |
| `OPA`               | creates a second policy language and policy center                                                               |
| `CUE`               | adds another schema and evaluation dialect where TOML plus JSON Schema plus Python checks already cover the need |

The test is simple:

if a tool adds a second center for policy, truth, or lifecycle, it is probably wrong for this repo.

### Docker-first answer for PostgreSQL

The rule is:

- if PostgreSQL is part of a canonical repo-owned local runtime stack, it belongs in Docker;
- if a developer runs a personal scratch PostgreSQL unrelated to governed local runtime, that is not
  a canonical repo surface and does not define repository policy.

So the canonical answer is yes: governed PostgreSQL belongs in Docker.

---

## Package Topology Target

Package topology must follow kernel ownership, not historical accidents.

### Derived package array

The accepted target package ontology is:

#### Shared track

- `di-effect-core`: pure kernel semantics only
- `di-effect-compat`: compatibility boundary only
- `di-effect-stdlib`: generic utility substrate
- `di-effect-contracts`: provider-neutral declarations, schemas, manifests, registries
- `di-effect-surface`: shared invocation surfaces
- `di-effect-adapters`: provider-specific bindings and backend integrations
- `di-effect-test`: shared proof helpers

#### System rail

- `di-effect-governance`: repo governance semantics, subject/transition/chronicle meaning
- `di-effect-cli`: local human and agent repository interaction shell
- `di-effect-tooling`: operations, generation, packaging, docsops, quality automation

#### Capability rail

- `di-effect-ai`
- `di-effect-data`
- `di-effect-orchestration`
- `di-effect-observability`
- `di-effect-security`

### Unique-owner rule

Every recurring concern must have exactly one canonical owner.

That includes, at minimum:

- graph substrate,
- graph contracts,
- path normalization,
- runtime locator resolution,
- transition capsule continuity,
- chronicle projection,
- command kernel,
- package metadata truth,
- docs topic ownership,
- config layout rules.

### Example: `graph` and `core`

The question is not "does `core` already have graph code".
The question is "what kind of graph is it".

The correct split is:

- generic graph algorithms and data utilities belong in shared substrate, usually `di-effect-stdlib`;
- graph-shaped contracts or interchange types belong in `di-effect-contracts`;
- kernel-specific dependency graph semantics belong in `di-effect-core` only if they are truly part
  of kernel meaning;
- any duplicate graph helpers outside those owners are residue and should be erased.

If two packages both own the same kind of graph logic, the repo is still violating SSOT and DRY.

---

## What This Plan Must Eliminate

This plan is only successful if it removes the following failure modes at the root:

1. repeated implementation of the same core capability in multiple packages,
1. repeated explanation of the same concept across many docs,
1. weak early-stage constraints that allow divergence until review or later,
1. planning that fails to force reuse and owner resolution before implementation,
1. workflow islands that can only be reconciled by human memory,
1. batch growth that destroys semantic closure and makes proof impossible.

The repository should behave as if redundant shapes had never been allowed to stabilize.

---

## Full Landing Program

### Phase 0: Freeze and fracture the current oversized batch

This is the immediate priority.

The current `task/kernel-convergence` worktree already carries a very large staged set.
Continuing to expand scope inside that batch is incorrect.

#### Objective

Convert one ambiguous mega-batch into closeout-capable semantic batches.

#### Required slices

At minimum, split along these axes:

1. MCP and command-surface convergence,
1. chronicle and transition runtime substrate,
1. handoff and continuity projection surfaces,
1. config and environment layout convergence,
1. Docker and runtime policy convergence,
1. OpenSpec and ADR/DEC alignment,
1. package topology and dependency boundary convergence,
1. docs compaction and topic-owner consolidation.

#### Proof requirement

Each slice must have:

- one explainable scope,
- one validation closure,
- one explicit artifact trail,
- one precise staging boundary.

### Phase 1: Finish front-loaded hygiene and environment hardening

The repository still needs stronger preconditions before deeper convergence continues.

#### Hard requirements

- UTF-8 only
- BOM zero tolerance
- newline normalization
- Python `snake_case`
- `mdformat` in the active proof path
- removal of `uv.lock` residue from canonical workflow
- reproducible local bootstrap without machine-specific missing tools
- package deployment contract checks left-shifted

#### Result

A new collaborator or new chat session should be able to converge the workspace without hidden
machine state.

### Phase 2: Rebind branch scope to one active program-level OpenSpec change

Current branch scope is broader than the active change folders.
That is unsafe.

#### Objective

One branch should map to one explicit program change or to a formally defined stack of tightly related
changes.

#### Rule

If branch scope cannot be explained by one active change program, the branch is not ready for more
implementation.

### Phase 3: Turn advisory governance into blocking governance

Observe-only gates are useful for discovery, but not enough for kernel landing.

#### Left-shift targets

- package boundary violations
- duplicate owner surfaces
- legacy terminology residue
- non-canonical config layout
- markdown drift
- BOM and encoding drift
- deployment contract drift
- OpenSpec completeness and routing drift

#### Rule

Repeated failures must move earlier until they are prevented by construction or by changed-scope
proof.

### Phase 4: Converge package topology destructively

This is the main structural refactor.

#### Required moves

- extract shared substrate out of overloaded hosts,
- reduce junk-drawer package scope,
- erase thin wrapper packages that add no semantics,
- converge helper duplication on one owner,
- enforce import direction through proof tooling,
- fold staging shells when their residue is fully absorbed.

#### Success signal

The repo package tree becomes MECE enough that a new file has one obvious home.

### Phase 5: Converge docs by topic ownership, not by file count

The goal is not fewer docs by itself.
The goal is one owner per topic and zero parallel explanations.

#### Required moves

- assign one canonical owner doc for each topic,
- archive or delete repeated explanation docs,
- convert repeated wording into generated projections where appropriate,
- keep indexes as maps, not second explanations,
- force doc changes through `mdformat` and registry checks.

#### Success signal

A topic can be reconstructed by reading the canonical owner doc plus generated index links, not by
searching the repo for similar prose.

### Phase 6: Finish workflow and runtime convergence

#### Required moves

- keep `git worktree` as the only tracked local mutation substrate,
- keep `GitLab` as projection only,
- retire `YouTrack` from active flow,
- remove fixed seat semantics from active contracts,
- converge handoff, checkpoint, registry, and chronicle continuity on one transition capsule,
- keep Temporal as the durable transition executor,
- keep governed local runtime services Docker-first.

#### Success signal

The collaboration runtime can be reconstructed from worktree state, OpenSpec state, chronicle, and
continuity capsules without hidden provider state.

### Phase 7: Install the self-repair loop as a permanent repository function

This is the actual `meta thinking` landing.

#### Inputs

- chronicle patterns,
- proof failures,
- duplication detections,
- architecture boundary violations,
- late-stage failure clusters,
- repeated waivers and exception expiry.

#### Outputs

- compaction changes,
- new or tightened proof rules,
- owner-map corrections,
- package fold or extraction proposals,
- `tao` refinements only when lower layers cannot solve the pattern.

#### Success signal

The repository gets structurally simpler as it evolves, not structurally noisier.

---

## Why Current Pre-Work Is More Urgent Than More Local Refactor

The user-level concern is valid: the main task is full `tao system` landing, not local cleanup for
its own sake.

But the current risk profile changes the execution order.

When one worktree already contains a very large staged batch:

- proof scope becomes unclear,
- OpenSpec binding becomes weak,
- merge and archive risk become very high,
- human review becomes lossy,
- hidden regressions become more likely,
- and the branch stops being a reliable semantic unit.

That makes continued refactoring inside the same unsliced batch a direct threat to the main task.

So batch fracture and precondition hardening are not side quests.
They are prerequisites for landing the kernel correctly.

---

## Continuity, Long Sessions, and History Loss

The current JetBrains AI Chat plus underlying agent model does not provide an independent fully
privileged autonomous background operator outside the chat session.

Therefore the repository must externalize continuity into tracked artifacts, not hidden chat memory.

### What must be externalized

- active OpenSpec change state,
- blueprint and ADR/DEC updates,
- proof outputs,
- checkpoint JSON,
- handoff markdown and JSON,
- transition capsule continuity,
- chronicle facts,
- exact next action.

### Correct closeout rhythm

After each semantic batch:

1. run the batch proof closure,
1. update the governing artifacts,
1. create or refresh checkpoint and handoff records,
1. precisely stage only the batch scope,
1. then continue to the next batch.

Do not wait for a huge end-of-session closeout.
That loses continuity and increases replay cost.

### Recovery rule after chat history loss

A new session should be able to recover by reading, in order:

1. `system/tao.md`,
1. this blueprint,
1. active ADR and DEC deltas,
1. active OpenSpec change folders,
1. latest checkpoint and handoff artifacts,
1. current worktree Git state,
1. latest chronicle and proof outputs.

If that chain is insufficient, the repository still depends too much on hidden chat memory.

---

## Acceptance Criteria

This blueprint is only considered landed when all of the following are true:

1. every active subject resolves to one canonical owner surface,
1. every durable change can be mapped to `tao`, `ADR` or `DEC`, `spec`, proof, and chronicle,
1. `YouTrack` and fixed seats no longer define active workflow semantics,
1. canonical local runtime services are Docker-first, including governed PostgreSQL,
1. duplicate code and duplicate prose trend downward under automated pressure,
1. package boundaries are enforced by proof tooling rather than by taste,
1. docs become topic-owned and indexes stop duplicating explanations,
1. worktree scope can be reconstructed without hidden chat history,
1. repeated late failures are moved earlier or explicitly justified as inherently late,
1. the repository becomes easier to change as it becomes more powerful.

---

## Immediate Execution Order

For the current worktree, the next strict order is:

1. stop widening the current semantic batch,
1. produce and agree the fracture plan for the existing staged scope,
1. bind the branch to one program-level OpenSpec change,
1. harden blocking gates for encoding, markdown, boundaries, and residue,
1. finish high-value convergence targets such as oversized config and tooling modules,
1. continue destructive package and docs compaction in proofable slices,
1. keep updating continuity artifacts so the work survives chat loss.

This is the shortest path to the full landing.
Any attempt to skip these steps will create another round of parallel surfaces and cleanup debt.

---
>>>>>>> dev

## References

- [system/tao.md](../../../system/tao.md)
- [ADR-039](../../adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md)
- [ADR-041](../../adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md)
- [DEC-009](../../dec/accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md)
- [BP-023](bp-023-claim-centric-living-system-blueprint.md)
- [BP-024](bp-024-full-mechanism-coverage-and-convergence-map.md)
- [BP-025](bp-025-kernel-convergence-and-residue-erasure.md)
- [OpenSpec change workflow](../../../openspec/changes/README.md)
- [Cross-Dialog Continuity Protocol](../../planning/cutover/co-002-cross-dialog-continuity-protocol.md)

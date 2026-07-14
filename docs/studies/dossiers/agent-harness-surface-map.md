# Agent Harness Surface Map Dossier

- **Last Updated**: 2026-07-14
- **Status**: Candidate
- **Research class**: architecture exploration
- **Source corpus**: Tao, agent rules, active directive, OpenSpec specs, skills, MCP guidance,
  control-plane code, Chronicle code, and dated upstream README evidence
- **Normative status**: non-normative research; promoted requirements live in OpenSpec
- **Confidence**: high

## Question

What is an "agent harness" in this repository if the term is interpreted through Tao rather than
through one vendor, one prompt library, or one execution wrapper?

## Non-Goals

- This dossier does not promote OpenSpec, Spec Kit, Superpowers, MCP, or any other upstream project
  into repository authority.
- This dossier does not replace Tao, OpenSpec specs, active directives, tracked skills, MCP
  configuration, control-plane runtime state, or Chronicle.
- This dossier does not decide a new agent runtime, host plugin, or remote provider integration.
- This dossier does not claim the typed completion-claim change covers the full harness problem.

## Evidence Inventory

| Evidence                                            | Date       | Class | Notes                                                                                     |
| --------------------------------------------------- | ---------- | ----- | ----------------------------------------------------------------------------------------- |
| `system/tao.md`                                     | 2026-06-04 | Fact  | Defines Tao, Subject, Transition, Chronicle, and the executable chain.                    |
| `rules/agents/agents.md`                            | 2026-06-04 | Fact  | Defines linked task worktree discipline, branch roles, agent operating kernel, and gates. |
| `rules/agents/directives/active.md`                 | 2026-06-04 | Fact  | Defines active command-plane directive loading and fail-closed behavior.                  |
| `openspec/specs/agent-surface-contracts/spec.md`    | 2026-06-04 | Fact  | Owns backend-neutral agent entrypoints, shared skills, and machine-readable manifests.    |
| `openspec/specs/control-plane-coordination/spec.md` | 2026-06-04 | Fact  | Owns task worktrees, local-first coordination, closeout, and typed completion claims.     |
| `skills/README.md`                                  | 2026-06-04 | Fact  | Defines the tracked repository skill layer and machine interfaces.                        |
| `tools/mcp/README.md`                               | 2026-06-04 | Fact  | Defines MCP as a repo-local bridge/projection layer, not an authority surface.            |
| `docs/_meta/agent_manifest.json`                    | 2026-06-04 | Fact  | Lists stable agent-facing paths, but not their Tao-chain roles.                           |
| `docs/_meta/agent_harness_surface_map.json`         | 2026-06-05 | Fact  | Machine-readable map and residue ledger maintained by this change family.                 |
| OpenSpec upstream README                            | 2026-06-05 | Fact  | Shows proposal/spec/design/tasks/apply/archive as an AI-assisted spec workflow.           |
| GitHub Spec Kit README                              | 2026-06-05 | Fact  | Shows constitution, specify, plan, tasks, implement, analyze, extensions, and presets.    |
| Superpowers README                                  | 2026-06-05 | Fact  | Shows composable skills, worktrees, TDD, subagents, review, and branch finish workflows.  |
| Model Context Protocol architecture docs            | 2026-06-05 | Fact  | Shows protocol-level client/server/tool/resource/prompt boundaries.                       |

## Definition

An agent harness is the composed operating membrane that turns intent into governed transitions and
judged evidence.

In this repository, that membrane is not one executable, one prompt directory, one MCP server, one
skill, one issue tracker, or one spec workflow. It is the bounded composition of normative, runtime,
proof, projection, and archive surfaces along this chain:

`tao -> subject -> contract -> ir -> transition -> inscription -> chronicle -> evolve`

Therefore OpenSpec, Spec Kit, Superpowers, MCP, tracked skills, task worktrees, control-plane
leases, proof lanes, and Chronicle can all be "harness" in the broad sense. They are not peers in
authority. They occupy different positions in the chain.

## Findings

| Label            | Finding                                                                                | Notes                                                                                     |
| ---------------- | -------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- |
| Fact             | Tao is explicitly not a routing registry, projection surface, rule list, or mechanism. | Harness cannot become a new root ontology.                                                |
| Fact             | OpenSpec lives inside the transition layer as normative change lifecycle.              | It is harness surface for transition, not Tao.                                            |
| Fact             | The tracked skill layer owns agent-agnostic workflow bodies and machine interfaces.    | Skills are harness because they shape agent action before implementation.                 |
| Fact             | MCP is a bridge membrane over tools/resources/profiles.                                | It is harness because it shapes available capabilities, but it must not own semantics.    |
| Fact             | Control-plane runtime owns local tasks, leases, awareness, handoff, and closeout.      | It is harness because it shapes execution state and coordination.                         |
| Fact             | Chronicle is the only judged record of execution truth.                                | It is harness closeout ground, not planning prose.                                        |
| Inference        | A complete harness analysis must cover all layers from Tao through Chronicle.          | A prompt-only or executor-only definition is materially incomplete.                       |
| Inference        | The prior typed completion-claim implementation is valid but narrow.                   | It covers one projection gap; it does not map the whole harness.                          |
| Recommendation   | Keep the JSON map as machine-readable surface inventory.                               | It gives future checks and status projections a stable source to consume.                 |
| Recommendation   | Treat TDD as a feedback loop, not as generic final proof.                              | Behavior-changing harness work should start from a failing executable expectation.        |
| Recommendation   | Do not import Spec Kit or Superpowers as workflow authority.                           | Their patterns should be mined as evidence and translated through existing repo surfaces. |
| Closed hardening | Add a harness doctor that checks each mapped surface exists and stays bounded.         | Closed by the read-only agent harness governance check.                                   |

## Conversation Coverage Ledger

This dossier exists because the earlier implementation answer was too narrow. The typed
completion-claim work improved one projection, but it did not cover the full agent-harness question
raised across the conversation.

| Conversation demand                                          | Coverage in this change                                                                                                                          | Remaining boundary                                                                  |
| ------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------- |
| Research agent-harness best practice                         | Compares OpenSpec upstream, GitHub Spec Kit, Superpowers, and MCP as reference models.                                                           | External models remain evidence, not imported authority.                            |
| Combine with current repository facts                        | Maps Tao, agent entrypoints, directives, OpenSpec, skills, MCP, control plane, worktrees, proofs, and Chronicle.                                 | The map is descriptive metadata checked by governance, not a runtime authority.     |
| Think from Tao and first principles                          | Defines harness as the Tao-chain membrane from intent to judged evidence.                                                                        | Tao remains the source text; the map must not become a second ontology.             |
| Allow creative or destructive design                         | Identifies authority-flattening and wrapper preservation as defects; keeps only bounded owner surfaces.                                          | Destructive cleanup still requires subject-specific OpenSpec transitions.           |
| Treat OpenSpec, Spec Kit, Superpowers, and skills as harness | Classifies them as harness surfaces or external harness analogues, not as out-of-scope tooling.                                                  | Only repo-local OpenSpec and tracked skills are normative here.                     |
| Require TDD to appear in the harness, not only in rhetoric   | Adds a checked `feedback_loops` row that names failure signal, implementation response, refactor signal, and proof refs.                         | The loop governs behavior-changing harness work; it is not a new lifecycle root.    |
| Move from analysis to implementation                         | Adds machine JSON, dossier, registry projection, OpenSpec deltas, doctor proof, residue/status reports, and maintenance-question queue metadata. | Status remains derived from the map instead of becoming a new authority.            |
| Close out without overclaiming                               | Records completion claims as one projection and requires wider mapped-family evaluation for full claims.                                         | Full execution truth still depends on validation, archive, and task closeout proof. |

## First-Principles Completeness Tests

| Test                                         | Required answer | Reason                                                                                 |
| -------------------------------------------- | --------------- | -------------------------------------------------------------------------------------- |
| Can one tool be the harness?                 | No              | A single tool can expose a surface, but harness is the composition over the Tao chain. |
| Can one workflow be the root?                | No              | OpenSpec and Spec Kit-like workflows live under transition or comparison evidence.     |
| Can one prompt or skill layer be enough?     | No              | Skills shape action, but proof, runtime state, Chronicle, and archive still matter.    |
| Can completion claims close the whole topic? | No              | They are a bounded evolve/projection read model over existing closeout evidence.       |
| Can external references override repo truth? | No              | They can reveal missing categories, but authority must be promoted through OpenSpec.   |
| Can the map stay prose-only?                 | No              | The JSON map gives future checks and projections a concrete object to consume.         |
| Can final proof substitute for TDD?          | No              | Closeout proof settles claims; TDD supplies the first failure signal for new behavior. |

## Destructive Option Set

Creative or destructive design is justified only when it reduces duplicate authority and improves
the Tao chain. The useful destructive direction is therefore not "add a harness runtime"; it is
"delete false roots and force every harness claim through an owner layer."

| Option                                                 | Judgment           | Rationale                                                                                        |
| ------------------------------------------------------ | ------------------ | ------------------------------------------------------------------------------------------------ |
| Replace OpenSpec with a generic harness phase model    | Reject             | It would erase the repository's normative transition owner.                                      |
| Promote Spec Kit or Superpowers into repo authority    | Reject             | They are valuable comparison models, but importing their phases would create a second authority. |
| Add a new top-level harness capability                 | Reject             | The problem is classification and boundary, not an unowned new lifecycle.                        |
| Collapse host wrapper roots into tracked truth         | Accept when scoped | Host roots should remain consumers; canonical truth belongs to repo-tracked surfaces.            |
| Require every harness claim to name evaluated surfaces | Accept             | This directly prevents the local-slice overclaim that triggered the renewed analysis.            |
| Add a harness doctor that checks mapped surfaces       | Closed             | Implemented as a read-only repository governance check.                                          |
| Treat tests only as final closeout evidence            | Reject             | It misses the red/green/refactor loop that should shape behavior-changing harness work.          |
| Add a checked test-first feedback-loop row             | Closed             | Implemented as `feedback_loops[test-first-feedback-loop]` in the machine map and status report.  |
| Bind completion claims to Chronicle evidence           | Closed by slice    | Closed in the control-plane completion-claim read model.                                         |

## Tao Alignment

| Tao anchor  | Harness reading                                       | Current repository surface                                                                       | Residual risk                                                                                             |
| ----------- | ----------------------------------------------------- | ------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------- |
| Tao         | Source of judgment and compression.                   | `system/tao.md`                                                                                  | External workflow terms can smuggle in a second ontology.                                                 |
| Subject     | The governed semantic object.                         | OpenSpec capability, doc registry entry, package owner, task subject.                            | One chat can blur multiple subjects into one broad "harness" topic.                                       |
| Contract    | Portable, machine-checkable obligations.              | Agent rules, active directive JSON, skills interface, docs registry, OpenSpec delta.             | Some surfaces list paths without layer semantics.                                                         |
| IR          | Normalized intent before execution.                   | OpenSpec proposal/design/tasks, MCP profile composition, control-plane task metadata.            | Intent can remain chat-local if not projected into artifacts.                                             |
| Transition  | Governed movement over subjects.                      | Task worktree, OpenSpec apply/archive, local closeout, integration replay.                       | Execution can look done before publication or CI proof exists.                                            |
| Inscription | Binding of executed transition to artifacts and refs. | Commit, task closeout archive, test-first feedback loop, proof commands, retained evidence rows. | Proof can be reported generically instead of claim-attached.                                              |
| Chronicle   | Judged execution truth.                               | `var/system/chronicle.jsonl`, control-plane event stream, retained evidence.                     | Older or absent Chronicle rows must remain explicit claim gaps, not inferred readiness.                   |
| Evolve      | Compaction and repair from observed execution truth.  | OpenSpec archive, closeout audit, policy gates, harness doctor, residue status.                  | Without a generated status projection, repeated harness debates still require reading multiple artifacts. |

## Surface Map

| Surface family    | Tao layer   | Axis        | Canonical examples                                                                  | What it owns                                                                     | What it must not own                         |
| ----------------- | ----------- | ----------- | ----------------------------------------------------------------------------------- | -------------------------------------------------------------------------------- | -------------------------------------------- |
| Tao               | tao         | normative   | `system/tao.md`                                                                     | Judgment, compression, boundary.                                                 | Routing, projection, mechanism.              |
| Agent entrypoints | contract    | normative   | `AGENTS.md`, `rules/agents/agents.md`                                               | Activation order, operating kernel, worktree discipline.                         | OpenSpec lifecycle, Chronicle fact truth.    |
| Active directives | contract    | normative   | `rules/agents/directives/active.md`, directive JSON                                 | Active repo-wide policy and fail-closed gates.                                   | General methodology or execution history.    |
| OpenSpec          | transition  | normative   | `openspec/specs`, `openspec/changes`, OpenSpec governance skills                    | Change lifecycle and acceptance semantics.                                       | Tao, leases, provider mutation.              |
| Skills            | contract    | normative   | `skills/README.md`, `skills/*/SKILL.md`, `skills/*/agents/interface.yaml`           | Workflow methods and activation contracts.                                       | Lifecycle truth or host wrapper authority.   |
| MCP               | ir          | projection  | `tools/mcp/README.md`, `.config/tooling/mcp/*.toml`                                 | Tool/resource/profile membrane.                                                  | Tool semantics or lifecycle authority.       |
| Control plane     | transition  | evidentiary | `packages/di-effect-cli/src/di_effect_cli/control_plane`, `var/tools/control_plane` | Tasks, leases, awareness, handoff, local closeout.                               | Remote publication authority.                |
| Task worktrees    | transition  | evidentiary | `task/*`, `integration/*`, closeout command                                         | Local execution isolation and replay.                                            | Remote review publication.                   |
| Proof lanes       | inscription | evidentiary | tests, policy checks, feedback loops, retained evidence                             | Executable failure signals, proof closure, and refactor evidence.                | Normative requirements intent.               |
| Chronicle         | chronicle   | evidentiary | `var/system/chronicle.jsonl`, chronicle tooling                                     | What happened.                                                                   | What should have happened.                   |
| Machine manifests | contract    | projection  | `docs/_meta/agent_manifest.json`, `docs/_meta/agent_harness_surface_map.json`       | Stable machine projections for cold-start and checks.                            | Source normative text.                       |
| Completion claims | evolve      | projection  | `completion_claims.py`, control-plane status/convergence/awareness payloads         | Bounded claim projection over closeout, Chronicle, public refs, and CI evidence. | Lifecycle mutation or remote provider calls. |

## External Reference Models

| Reference       | Observed harness pattern                                                                     | Mechanism facets                                                                           | Repository projection                                                                                     |
| --------------- | -------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------- |
| OpenSpec        | Proposal, specs, design, tasks, apply, archive.                                              | Spec change lifecycle, task decomposition, archive closeout.                               | Repo-local OpenSpec specs/changes and agent-surface contracts remain the normative transition projection. |
| GitHub Spec Kit | Constitution, specify, plan, tasks, implement, analyze, extensions, presets.                 | Governing principles, spec change lifecycle, task decomposition, implementation execution. | Used as comparison evidence for surface families, OpenSpec contracts, and proof lanes.                    |
| Superpowers     | Skills, automatic skill checks, TDD, worktrees, subagent development, review, branch finish. | Skills/methods, quality feedback loop, isolated worktrees, review closeout.                | Used as comparison evidence for tracked skills, task worktrees, and proof-lane feedback loops.            |
| MCP             | Client/server protocol, tools, resources, prompts, transports.                               | Tool/resource protocol and adapter membrane.                                               | Used as comparison evidence for the repo-local MCP projection layer and thin bridge guidance.             |

## Gaps

| Gap                                                        | Impact | Closure candidate                                                                                   |
| ---------------------------------------------------------- | ------ | --------------------------------------------------------------------------------------------------- |
| No harness map before this change                          | high   | Closed by `docs/_meta/agent_harness_surface_map.json`.                                              |
| Completion claims need Chronicle-bound proof               | medium | Closed by control-plane completion claims that require matching Chronicle task evidence.            |
| Harness doctor was structural, not status-bound            | medium | Closed by `residue_status` rows and governance validation of proof refs and next actions.           |
| External workflow vocabulary can drift into authority text | medium | Closed by the agent-harness doctor that blocks external analogue terms in agent authority surfaces. |
| Spec, skill, MCP, and control-plane maps are separate      | medium | Closed by the read-only generated harness status report over the map and residue ledger.            |
| Test-first feedback loop was not machine-readable          | medium | Closed by checked `feedback_loops` rows and status projection.                                      |
| Maintenance questions were prose-only                      | medium | Closed by owner, opened-date, status, cadence validation, and unresolved-count projection.          |

## Residue Status

| Residue                           | Status   | Owner surface     | Evidence posture                                                           |
| --------------------------------- | -------- | ----------------- | -------------------------------------------------------------------------- |
| Wide harness coverage principle   | accepted | machine-manifests | Bound to the machine map, dossier, and OpenSpec surface contract.          |
| Agent harness surface map         | closed   | machine-manifests | Bound to machine JSON, dossier, and OpenSpec requirements.                 |
| Agent harness doctor              | closed   | machine-manifests | Bound to governance checker implementation, tests, and spec.               |
| Chronicle-bound completion claims | closed   | completion-claims | Bound to completion-claim implementation, tests, and control-plane spec.   |
| Agent harness residue status      | closed   | machine-manifests | Bound to schema-v2 map, governance checker, tests, and spec.               |
| Generated harness status report   | closed   | machine-manifests | Bound to the status report builder, CLI command, tests, and spec.          |
| External vocabulary drift guard   | closed   | agent-entrypoints | Bound to the agent-harness doctor, focused tests, and spec.                |
| Test-first feedback-loop contract | closed   | proof-lanes       | Bound to feedback loop row validation, status projection, tests, and spec. |

## Maintenance Question Queue

| Question                        | Status   | Owner surface     | Opened     | Decision date | Review cadence     | Decision surface                    |
| ------------------------------- | -------- | ----------------- | ---------- | ------------- | ------------------ | ----------------------------------- |
| Status report artifact posture  | decided  | machine-manifests | 2026-06-05 | 2026-06-05    | on-contract-change | OpenSpec agent-surface contracts    |
| Strong claim Chronicle evidence | decided  | completion-claims | 2026-06-05 | 2026-06-05    | on-closeout-claim  | OpenSpec control-plane coordination |
| Generated map source            | deferred | machine-manifests | 2026-06-05 |               | on-contract-change | OpenSpec agent-surface contracts    |

Decision for status report artifact posture: the generated harness status report remains an
on-demand read-only command projection. Tracking it as a DocOS artifact would duplicate machine-map
and repository path authority unless a future OpenSpec change supplies source ownership and
freshness proof.

Decision for strong claim Chronicle evidence: stronger completion claims require bounded Chronicle
refs. Retained proof evidence can support the claim, but it cannot replace Chronicle evidence.

Deferred trigger for generated map source: revisit when agent harness facts gain a second governed
source or repeated maintenance edits duplicate map content across tracked artifacts. Until then, the
checked JSON map remains the bounded machine manifest.

## Risks

| Risk                                             | Impact | Required closure                                                                |
| ------------------------------------------------ | ------ | ------------------------------------------------------------------------------- |
| Over-defining harness as a new ontology          | high   | Keep Tao as source text and OpenSpec as normative transition layer.             |
| Under-defining harness as only execution tooling | high   | Require coverage of OpenSpec, skills, MCP, control plane, Chronicle, and proof. |
| Treating research as normative                   | medium | Promote requirements through OpenSpec only.                                     |
| Importing upstream phase gates                   | medium | Translate upstream evidence through existing repo surfaces.                     |

## Promotion Map

| Finding to promote                | Target surface                                   | Required proof                                                |
| --------------------------------- | ------------------------------------------------ | ------------------------------------------------------------- |
| Harness map is required context   | `openspec/specs/agent-surface-contracts/spec.md` | OpenSpec validate and docs registry checks.                   |
| Machine map should be consumable  | `docs/_meta/agent_harness_surface_map.json`      | JSON parse validation and docs/OpenSpec references.           |
| Residue status should be checked  | repository governance check                      | Closed by schema-v2 residue validation and focused tests.     |
| Chronicle-bound completion claims | control-plane completion-claim read model        | Closed by control-plane tests with retained Chronicle events. |
| Generated harness status report   | machine-manifest projection                      | Closed by read-only human and JSON report command proof.      |
| External vocabulary drift guard   | agent-entrypoint authority check                 | Closed by scoped external analogue vocabulary drift proof.    |
| Test-first feedback loop          | proof-lane posture inside agent surface contract | Closed by feedback loop row validation and status projection. |

## Open Questions

None.

## Deferred Questions

1. Should the machine map become generated from multiple SSOT files after the first stable schema
   proves useful? Deferred until a second governed source or repeated duplicated maintenance edits
   exist.

## Review Triggers

- A new agent entrypoint, skill family, MCP profile, OpenSpec schema, or control-plane provider is
  added.
- A future task claims to improve "agent harness" without touching or explicitly excluding the
  mapped surface families.
- A behavior-changing harness task starts implementation without a failing executable expectation or
  an explicit reason why the change is non-behavioral.
- Repeated completion or closeout defects show that `publication_complete` or local completion
  claims need Chronicle-bound evidence.

## Explicit Exclusions

| Date       | Change                                         | Triggered surfaces    | Exclusion rationale                                                                                                                                                              | Proof                                                                                 |
| ---------- | ---------------------------------------------- | --------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------- |
| 2026-06-08 | `docos-governance-gate-convergence-20260608`   | OpenSpec, proof-lanes | DocOS relation-integrity gate wiring changes docs validation and tests; it does not change harness scope.                                                                        | OpenSpec delta, `docs check fast`, changed-test selector, policy fast relation check. |
| 2026-06-08 | `docos-registry-id-repair-20260608`            | OpenSpec              | DocOS registry ID repair changes document identity metadata only; it does not change harness scope.                                                                              | OpenSpec delta, registry validation, relation integrity, docs fast, policy fast.      |
| 2026-06-08 | `docos-guide-registry-id-repair-20260608`      | OpenSpec              | DocOS guide registry ID repair changes document identity metadata only; it does not change harness scope.                                                                        | OpenSpec delta, registry validation, relation integrity, docs fast, policy fast.      |
| 2026-06-08 | `docos-constitutional-model-20260608`          | OpenSpec              | DocOS constitutional model clarifies documentation authority semantics; it does not change harness scope.                                                                        | OpenSpec delta, docs fast, policy fast.                                               |
| 2026-06-08 | `docos-semantic-audit-20260608`                | OpenSpec              | DocOS semantic audit records documentation evidence only; it does not change harness scope.                                                                                      | OpenSpec delta, docs fast, policy fast.                                               |
| 2026-06-08 | `docos-navigation-authority-ladder-20260608`   | OpenSpec              | DocOS navigation authority ladder changes documentation routing only; it does not change harness scope.                                                                          | OpenSpec delta, docs fast, policy fast.                                               |
| 2026-06-08 | `docos-semantic-audit-automation-20260608`     | OpenSpec, docs checks | DocOS semantic audit automation adds a docs governance report/check; it does not change harness scope.                                                                           | OpenSpec delta, semantic-audit check, docs fast, policy fast.                         |
| 2026-06-09 | `docs-knowledge-system-convergence`            | OpenSpec              | DocOS knowledge-system convergence changes documentation routing and projection classification only.                                                                             | OpenSpec delta, docs fast, semantic-audit check, policy fast.                         |
| 2026-06-09 | `docs-lifecycle-prune`                         | OpenSpec              | Docs lifecycle pruning removes stale docs/redirect residue and does not change agent harness scope.                                                                              | OpenSpec delta, docs fast, policy fast.                                               |
| 2026-06-09 | `docs-system-rebalance-20260609`               | OpenSpec, proof-lanes | DocOS rebalance closes documentation structure findings through archive compression and owner dispositions.                                                                      | OpenSpec delta, rebalance check, focused rebalance tests, docs fast, policy fast.     |
| 2026-06-09 | `docs-archive-ecosystem-prune`                 | OpenSpec              | Docs archive ecosystem pruning compresses archived planning evidence only; it does not change harness scope.                                                                     | OpenSpec delta, docs fast, policy fast.                                               |
| 2026-07-14 | `remote-recovery-governance-deletion-20260714` | proof-lanes           | Changed-scope materialization now excludes deleted target paths; this corrects diff semantics without changing agent harness behavior, mapped surfaces, or proof-lane authority. | Focused materialization regression, real ref materialization, policy fast.            |
| 2026-07-14 | `prepush-target-scope-deletion-20260714`       | proof-lanes           | Pre-push now separates raw planning paths from target-side governance facts; it preserves the existing harness topology, mapped surfaces, and proof-lane authority.              | Focused hook regression, real submit-range scope check, policy fast.                  |
| 2026-07-14 | `prepush-full-policy-markdown-format-20260714` | OpenSpec              | Markdown formatting repairs stale rendered text in live OpenSpec and reference docs; it changes neither harness behavior, mapped surfaces, nor proof-lane authority.             | Canonical formatter, DocOS artifact check, policy fast.                               |
| 2026-07-14 | `ruff-ignored-advisory-governance-budget`      | OpenSpec              | A narrow `proof-baseline` repair removes one new E501 without changing harness behavior, mapped surfaces, lifecycle authority, or proof-lane topology.                           | Strict Ruff audit, focused epoch tests, OpenSpec validation, policy fast.             |

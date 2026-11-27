---
subject: di-effect:decision:dr-0041:appendix
role: explanation
state: canonical
relations:
  part_of: ../dr-0041-mece-package-ontology-and-extension-modes.md
---

# DR-0041 Appendix

This page holds the structural skeleton, the fold map and the growth cases of
[DR-0041](../dr-0041-mece-package-ontology-and-extension-modes.md). They qualify the ontology and
certify no implementation and no migration. The record owns the choice and its revisit condition.

## Structural skeleton

The anchors, with the owner each one had when the record was written:

| Anchor       | Meaning                                     | Primary owner                                   |
| ------------ | ------------------------------------------- | ----------------------------------------------- |
| `tao`        | objective function and invariants           | `system/tao.md` plus accepted decisions         |
| `subject`    | canonical semantic object with one owner    | capability and governance packages              |
| `transition` | governed movement over one or more subjects | changes, policy runs, runtime execution         |
| `chronicle`  | canonical judged execution memory           | `di-effect-governance` and the chronicle stream |

The intermediate structures:

| Structure     | Meaning                                                         | Primary owner                                      |
| ------------- | --------------------------------------------------------------- | -------------------------------------------------- |
| `contract`    | stable typed declaration and schema                             | `di-effect-contracts`                              |
| `ir`          | normalized internal representation that survives shell churn    | contract type layer plus capability-owned builders |
| `inscription` | tracked marked output carried into or out of chronicle judgment | governance and surface or adapter compilers        |

The replaceable shells:

| Shell        | Meaning                                              | Typical owners                                       |
| ------------ | ---------------------------------------------------- | ---------------------------------------------------- |
| `package`    | code organization shell                              | package array                                        |
| `surface`    | human or agent invocation shell                      | CLI, MCP, API, web                                   |
| `adapter`    | provider-specific backend shell                      | databases, cloud, AI, observability, orchestrators   |
| `worker`     | asynchronous or remote execution shell               | Temporal and future worker fabrics                   |
| `artifact`   | distributed or generated material shell              | packaged configs, OCI bundles, Wasm modules, reports |
| `projection` | disposable derived view                              | GitLab, dashboards, indexes, exports                 |
| `proof`      | verification closure over transitions and chronicles | tests, checks, drills, acceptance lanes              |

The package array must serve this skeleton instead of replacing it. The `system/tao.md` and
`di-effect-contracts` owners in the tables above left the repository on 2026-11-15 and 2026-11-14;
the record's Evidence and Revisit says what that left.

## Target fold map

The product rows hold today. The last row's target left the repository, so its row is marked.

| Residue category                           | Target state                                                                                                            | State |
| ------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------- | ----- |
| retired async execution shell              | converged into `di-effect-core.concurrency.asyncio` and `di-effect-core.scope.asyncio`                                  | holds |
| retired utility collection shell           | converged into `di-effect-stdlib.interop.collections`                                                                   | holds |
| retired computation facade shell           | fold into `di-effect-core`                                                                                              | holds |
| retired data execution projections         | fold into `di-effect-data`                                                                                              | holds |
| retired distributed data projection        | fold into `di-effect-data`                                                                                              | holds |
| retired event transport projection         | split across `di-effect-orchestration` and `di-effect-adapters`                                                         | holds |
| retired orchestration behavior projections | fold into `di-effect-orchestration`                                                                                     | holds |
| retired stream transport projection        | split across `di-effect-orchestration` and `di-effect-adapters`                                                         | holds |
| retired utility serde and text shells      | converged into `di-effect-stdlib.interop.serialization`, `di-effect-stdlib.runtime.system`, and `di-effect-stdlib.text` | holds |
| retired validation shells                  | converged into `di-effect-core.diagnostics.validation` and `di-effect-stdlib.interop.validation`                        | holds |
| standalone performance residue package     | converged into `di-effect-core.runtime`, `di-effect-stdlib.runtime.parallel`, and `di-effect-adapters.cache.redis`      | holds |
| retired adapter staging hosts              | dissolved into `di-effect-adapters`                                                                                     | holds |
| retired invocation surface projections     | converged into the transport forms of `di-effect-surface`                                                               | left  |

The event-transport row named `di-effect-contracts` in the original; the row holds for the two
kept hosts. The invocation-surface row's target host left on 2026-11-14, and the row records that
the shapes left with it.

## Future-proofing axes

The skeleton must reserve space for the repository's future, so that new systems extend the same
architecture instead of creating parallel control planes.

1. Multi-surface growth. A new delivery surface must enter through `surface`, compile from shared
   IR, and write chronicle through the same governance path.
2. Multi-provider growth. A new vendor must enter through `adapters` behind existing contracts and
   projection IR instead of forking capability semantics.
3. Multi-worker growth. A new asynchronous or remote path must consume `execution_ir` and emit
   `chronicle_ir` instead of inventing provider-local runtime state models.
4. Self-evolution growth. Reflection, residue detection, refactor opportunity mining and policy
   tightening must be governed as chronicle facts plus governance transitions, not as ad hoc
   scripts with isolated memory.
5. Artifact growth. Generated docs, reports, packaged configs, MCP manifests, examples and exported
   payloads must all be projections from contract or IR owners. None of them may become semantic
   truth.
6. Replacement growth. Replacing CLI hosts, MCP hosts, workflow backends, packaging backends or
   storage backends must preserve the skeleton roles instead of dragging ownership with the old
   implementation.
7. Model-assisted growth. Agentic planning, review, routing and self-correction must read and write
   through the same subject, contract and chronicle structure. Model intelligence is not a new
   ontology.

## Thought experiments

The design was stress-tested against the cases below. A case passes only if the kernel anchors stay
stable and ownership does not move upward into a projection shell.

1. Replace GitLab. Only projection and remote collaboration shells change; `tao`, `subject`,
   `contract`, `ir` and `chronicle` do not move.
2. Replace Temporal. Only worker and execution shells change; `execution_ir` and chronicle
   ownership stay stable.
3. Replace the MCP or CLI host. Only surface shells change; subject ownership, contracts, IR and
   chronicle do not move.
4. Replace PostgreSQL or the local persistence form. The runtime substrate and adapter shells may
   change, but the kernel records the same transitions and chronicle facts.
5. Add a new business domain. It adds new subjects, contracts, IR builders and capability
   realization, and it must not create a second kernel or a second governance center.
6. Rewrite package boundaries completely. Packages may be split, merged, renamed or retired as long
   as subject ownership, contract ownership, IR stability and chronicle continuity survive.
7. Kernel self-modification. If the self-evolution machinery is itself modified, the change still
   re-enters the same kernel as a governed subject and transition; no second meta-operating system
   is needed.
8. Air-gapped local recovery. If the remote projection disappears temporarily, the repository must
   still execute locally through worktrees, local surfaces, Docker-first runtime and chronicle
   continuity.
9. New artifact distribution form. If extension shipping moves to OCI artifacts, Wasm components or
   another form, only artifact and adapter shells change; contracts and IR remain authoritative.
10. Large-scale residue erasure. If historical residue is removed aggressively, the system still
    compiles, because the skeleton is rooted in anchors and intermediate structures, not in the
    historical package array.

## Extension modes

The record fixes the order and the transaction boundary. This page gives each mode's examples. The
modes run from the widest to the narrowest: contract, adapter, surface, worker, artifact, policy,
and in-process hook. A contract extension adds or refines a declaration without a runtime provider,
as in a capability or schema change in OpenSpec, a metadata registry entry, an MCP assembly
declaration, or a pipeline or manifest schema. An adapter extension adds a provider implementation
behind an existing contract, as in a new cloud, storage or database connector, orchestrator export
backend, AI provider binding, or observability backend adapter. A surface extension exposes an
existing capability through a new invocation surface, as in an MCP server, a CLI command or an API
or web endpoint. A worker extension adds a remote or asynchronous execution path over the same
contracts, as in Temporal activities and workflows or scheduler-triggered background execution. An
artifact extension ships or loads an extension as external material instead of import-time
coupling, as in OCI-distributed adapter bundles or WebAssembly components for sandboxed execution.
A policy extension changes runtime behavior by changing evaluation data or provider selection, as
in feature-gated rollout, provider selection policy, or environment-specific runtime behavior
selection. An in-process hook or plugin extension is used only when the extension must execute
inside the same process and the same semantic transaction boundary. Plugins are the narrowest
extension tool, not the default one.

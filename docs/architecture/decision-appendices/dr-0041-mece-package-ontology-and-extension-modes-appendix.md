---
subject: di-effect:decision:dr-0041:appendix
role: explanation
state: canonical
relations:
  part_of: ../../decisions/dr-0041-mece-package-ontology-and-extension-modes.md
---

# DR-0041 Appendix

This page holds the fold map and the examples of the extension modes of
[DR-0041](../../decisions/dr-0041-mece-package-ontology-and-extension-modes.md). They certify no implementation
and no migration; the record owns the choice and its revisit condition.

## Target fold map

The rows hold today.

| Residue category                           | Target state                                                                                                       | State |
| ------------------------------------------ | ------------------------------------------------------------------------------------------------------------------ | ----- |
| retired async execution shell              | converged into `di-effect-core.concurrency.asyncio` and `di-effect-core.scope.asyncio`                             | holds |
| retired utility collection shell           | converged into `di-effect-stdlib.interop.collections`                                                              | holds |
| retired computation facade shell           | fold into `di-effect-core`                                                                                         | holds |
| retired data execution projections         | fold into `di-effect-data`                                                                                         | holds |
| retired distributed data projection        | fold into `di-effect-data`                                                                                         | holds |
| retired event transport projection         | split across `di-effect-orchestration` and `di-effect-adapters`                                                    | holds |
| retired orchestration behavior projections | fold into `di-effect-orchestration`                                                                                | holds |
| retired stream transport projection        | split across `di-effect-orchestration` and `di-effect-adapters`                                                    | holds |
| retired utility serde and text shells      | converged into `di-effect-stdlib.runtime.system` and `di-effect-stdlib.text`; serialization is the core's          | holds |
| retired validation shells                  | converged into `di-effect-core.diagnostics.validation` and `di-effect-stdlib.interop.validation`                   | holds |
| standalone performance residue package     | converged into `di-effect-core.runtime`, `di-effect-stdlib.runtime.parallel`, and `di-effect-adapters.cache.redis` | holds |
| retired adapter staging hosts              | dissolved into `di-effect-adapters`                                                                                | holds |

The event-transport row named `di-effect-contracts` in the original; the row holds for the two kept
hosts.

## Extension modes

The record prefers extension modes wider than a plugin or an extra; this page gives each mode with
its examples. The modes run from the widest to the narrowest: contract, adapter, surface, worker,
artifact, policy, and in-process hook. A contract extension adds or refines a declaration without a
runtime provider, as in a capability or schema change in OpenSpec, a metadata registry entry, an MCP
assembly declaration, or a pipeline or manifest schema. An adapter extension adds a provider
implementation behind an existing contract, as in a new cloud, storage or database connector,
orchestrator export backend, AI provider binding, or observability backend adapter. A surface
extension exposes an existing capability through a new invocation surface, as in an MCP server, a
CLI command or an API or web endpoint. A worker extension adds a remote or asynchronous execution
path over the same contracts, as in scheduler-triggered background execution. An artifact extension
ships or loads an extension as external material instead of import-time coupling, as in
OCI-distributed adapter bundles or WebAssembly components for sandboxed execution. A policy
extension changes runtime behavior by changing evaluation data or provider selection, as in
feature-gated rollout, provider selection policy, or environment-specific runtime behavior
selection. An in-process hook or plugin extension is used only when the extension must execute
inside the same process and the same semantic transaction boundary. Plugins are the narrowest
extension tool, not the default one.

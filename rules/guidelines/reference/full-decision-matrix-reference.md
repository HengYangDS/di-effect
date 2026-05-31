# Full Decision Matrix Reference

This reference page is an index, not a second rules body. Follow the linked owner for the actual
rule, threshold, command, or registry fact.

---

## Contract

| Field     | Resolution                                                                                                                               |
| --------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| Authority | [Development Guidelines](../../guidelines.md), [Scope and Boundary](../decision/scope-boundary.md), and each linked owner in the matrix. |
| Trigger   | A reader needs to route a concern to its owner after the quick decision pages are insufficient.                                          |
| Action    | Use this reference page as a reference-only routing index; follow the linked owner before mutating facts.                                |
| Evidence  | Guideline link check, bundle check, and the proof gate named by the selected owner.                                                      |
| Stop      | Matrix decision diverging from owner page, stale link, reference page becoming a parallel policy owner, or missing owner proof.          |

---

## Master Decision Matrix

| Concern                | Trigger                                                             | Decision                                                                                       | Owner                                                                                                                       |
| ---------------------- | ------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| Tao alignment          | Judgment, boundary, compression, or evidence interpretation changed | Resolve through Tao before adding rules or policy prose                                        | [Tao source text](../../../system/tao.md)                                                                                   |
| Subject ownership      | New file, package, command, skill, tool, or doc surface             | Resolve one semantic owner and proof closure before mutation                                   | [Coverage Contract](../../README.md#coverage-contract)                                                                      |
| Transition lifecycle   | Governed change begins or changes public contract                   | Use OpenSpec/worktree/control-plane flow before implementation                                 | [Rules Root](../../README.md#tao-alignment)                                                                                 |
| Rule placement         | A durable fact is being added or moved                              | Run the placement test before editing                                                          | [Scope and Boundary](../decision/scope-boundary.md)                                                                         |
| Abstraction            | One or two occurrences                                              | Keep concrete; do not add a semantic owner                                                     | [Rule of Three](../decision/advanced-topics.md#rule-of-three)                                                               |
| Abstraction            | Third real duplication or owner collapse                            | Extract to the semantic owner                                                                  | [Structural Patterns](../decision/implementation-reference.md#structural-patterns-protocol-abc-composition)                 |
| Public API             | New supported surface or breaking change                            | Update the registry/ADR/DEC before implementation                                              | [API Evolution](../decision/advanced-topics.md#api-evolution)                                                               |
| Imports                | Cross-module or cross-package use                                   | Import concrete modules/symbols; do not use package-root projection                            | [Imports and Public API](../decision/context-rationale.md#imports-and-public-api)                                           |
| Python portability     | Version gap, backport, or syntax decision                           | Use the approved compatibility boundary                                                        | [Python Portability Matrix](python-portability-matrix.md)                                                                   |
| Module layout          | Any touched governed Python file                                    | Map each symbol to one schema section; omit empty sections                                     | [Module Structure](../decision/context-rationale.md#module-structure)                                                       |
| Export surface         | `__all__`, Exports, re-export shell, or forwarding module           | Delete the shell and move callers to the owner                                                 | [Imports and Public API](../decision/context-rationale.md#imports-and-public-api)                                           |
| Size and cohesion      | LOC, public symbol count, or flat sibling trigger fires             | Split by semantic concept, not by role suffix                                                  | [Module Split Strategy](../decision/context-rationale.md#module-split-strategy-cohesion-first)                              |
| Runtime contract       | Business failure, framework failure, or DI boundary                 | Use Result for business errors, typed exceptions for framework errors, and explicit DI markers | [Core Runtime Contracts](../decision/implementation-reference.md#core-runtime-contracts-result-effect-computation-injector) |
| Testing                | Behavior, failure path, or closeout evidence changed                | Prove with the narrowest gate that covers the risk                                             | [Quality Assurance](../decision/quality-assurance.md)                                                                       |
| Evidence and Chronicle | Closeout, handoff, projection, or post-failure repair               | Record machine-followable evidence; treat prose-only summaries as insufficient                 | [Coverage Contract](../../README.md#coverage-contract)                                                                      |
| Optimization           | Performance change requested                                        | Require profiling evidence and a threshold trigger                                             | [Optimization Gates](../decision/context-rationale.md#optimization-gates)                                                   |
| Documentation          | Canonical policy, registry, or runbook fact changed                 | Update the SSOT owner and metadata; link from rules                                            | [Document Metadata](../metadata/document-metadata.md)                                                                       |
| Commands               | Public command guidance or fallback needed                          | Use `di-effect ...` and the runbook registry                                                   | [SSOT Reference Map](ssot-reference-map.md)                                                                                 |
| Artifacts              | Generated output, cache, report, or local tool state                | Write under `var/`; never add root artifacts                                                   | [Artifact Paths](artifact-paths.md)                                                                                         |

---

## Use Rules

- If this matrix conflicts with a linked owner, fix this reference page.
- Do not copy rows into new policy prose; link to the owner.
- Add a row only when it routes a distinct concern that is not already covered above.

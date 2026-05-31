# Quick Reference

Decision-speed surface. Open the linked owner when a decision is ambiguous.

---

## Contract

| Field     | Resolution                                                                                                                             |
| --------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| Authority | [rules/guidelines.md](../../guidelines.md), [system/tao.md](../../../system/tao.md), SSOT owners, and linked reference owner maps.     |
| Trigger   | A common implementation, worktree, gate, threshold, or agent decision needs the shortest safe rule.                                    |
| Action    | Apply only the non-negotiable rule, then jump to the linked owner for detail or exception handling.                                    |
| Evidence  | The linked owner gate, changed-scope checks, and `di-effect docs bundle-guidelines --check` after edits.                               |
| Stop      | Ambiguous owner, threshold dispute, public contract change, missing gate evidence, or any need to copy reference facts into this page. |

---

## Kernel

```text
Tao: source of judgment, compression, boundary, and evidence interpretation.
Chain: tao -> subject -> contract -> ir -> transition -> inscription -> chronicle -> evolve.
SSOT: one owner for each fact.
MECE: one home for each concern.
DRY: one edit point for each pattern.
SOLID: small contracts, explicit dependencies, replaceable implementations.
Evidence-first optimization: profile before optimizing.
```

---

## Non-Negotiables

- Resolve the governed subject owner before creating or moving a surface.
- Work from a linked `task/*` worktree for tracked repo mutation.
- Keep generated output under `var/`; never add root artifacts
  ([Artifact Paths](../reference/artifact-paths.md)).
- Use `di-effect ...` for new public command guidance; do not add root command aliases or direct
  module invocation guidance.
- Use canonical concrete modules. Do not add package-root forwarding imports, re-export-only shells,
  alias shims, `retired_*`, or `deprecated_*` surfaces.
- Boundary-only package roots are docstring-only unless policy-approved package state is required.
  Do not add empty `__all__ = []`.
- Concrete modules outside approved compatibility boundaries omit `__all__` and Exports sections
  entirely.
- Public-looking top-level symbols must be intentional by name, section placement, and registry
  ownership. Otherwise make them private.
- Import symbols with `from package.module import Symbol`; bind modules with
  `import package.module as local_name`; do not project modules through package roots.
- Public modules/directories use names without `_`; private modules/directories start with `_` and
  are not imported across package boundaries.
- Python-portability is centralized. Do not add direct backport imports or call-site version checks.
- Module layout headers, thresholds, import-time call allowances, and governed paths are
  schema-bound in [rules/lint/module_layout.schema.json](../../lint/module_layout.schema.json).

---

## Runtime Contracts

```text
Python 3.12-3.14 supported; use native 3.12 syntax where it improves clarity.
Use modern generic forms for new code unless a local API contract requires legacy spelling.
Result[E, T] is the business failure channel.
Effect/Injector handlers return Result.
DI markers are explicit: Inject, Param, Value, ConfigKey.
```

---

## Worktree And Scope Stops

- Branch must be `task/<task-id>` for task mutation.
- Staged paths must be a strict subset of non-empty `task.files`.
- Untracked or renamed paths outside `task.files` block commit.
- Shared files require one `shared_file_owner_task_id`; only that task commits them.
- Task branches run scoped checks; full CI gates merge/review.
- `master` accepts promotions from `dev` only.

---

## Gates

- Canonical commands live in the
  [runbook registry](../../../docs/guides/reference/runbook-registry.md) and
  [SSOT Reference Map](../reference/ssot-reference-map.md).
- Default test matrix has zero skips; opt-in suites are deselected, not skipped.
- Use changed-scope gates for iteration and full gates for integration.
- Missing default baselines mean zero debt; do not recreate baseline files to pass a gate.

---

## Thresholds

| Topic               | Stop                                                                                                |
| ------------------- | --------------------------------------------------------------------------------------------------- |
| Module size         | Soft threshold fails as split-required; hard threshold blocks same change                           |
| Split trigger       | LOC > soft threshold OR public classes > 2 OR public functions > 8                                  |
| Flat directory      | Governed sibling modules at one level >= 8 require semantic subpackages                             |
| Section dividers    | Required when a module has >= 2 content sections excluding imports                                  |
| Class group headers | Required for class bodies > 200 LOC                                                                 |
| Coverage            | line >= 95%, branch >= 90%, critical paths 100%                                                     |
| Complexity          | CCN \<= 10, inheritance depth \<= 3, first-party import chain \<= 4                                 |
| Optimization        | profile evidence plus >10 ms and >100 calls/s, or >100 ms user latency, or unbounded >100 MB memory |

Details: [Context and Rationale](context-rationale.md).

---

## Agents

- Execution protocol: [rules/agents/agents.md](../../agents/agents.md)
- Autonomy defaults: [rules/agents/protocol/autonomy.md](../../agents/protocol/autonomy.md)
- Coordination: [rules/agents/protocol/coordination.md](../../agents/protocol/coordination.md)
- Active directive: [rules/agents/directives/active.md](../../agents/directives/active.md)

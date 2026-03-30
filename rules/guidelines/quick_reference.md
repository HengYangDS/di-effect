# Quick Reference Card

> Summary-only: use this section as a checklist; details live in the layers and appendices.

---

## Checklist

### Core Principles

```text
SSOT + MECE + DRY = Single source, no overlap, no redundancy
SOLID = Single Responsibility, Open/Closed, Liskov Substitution, Interface Segregation,
Dependency Inversion
Evidence-first optimization = Profile before optimize; do not add hot-path abstractions without data
```

### Non-Negotiables

- Keep the repo root clean; all generated output must live under the artifact root
  ([Artifact Paths](appendices/artifact_paths.md)).
- No import-time side effects in library modules.
- Explicit exports (`__all__`), no top-level package-root re-exports.
- Module layout headers are schema-bound; unknown headers are violations for library, script, test,
  and example modules.
- Public modules/dirs use names without `_`; private modules/dirs start with `_` and must not be
  imported across package boundaries.
- Compatibility boundary only; no direct backport imports or call-site version checks.
- Rule of Three before abstraction; composition over inheritance.

### Contracts and Compatibility

```text
Python 3.6-3.13 supported; do not use `from __future__ import annotations`
Result[E, T] only; Effect/Injector return Result; handlers return Result
DI markers required: Inject/Param/Value/ConfigKey
```

### Defaults and Gates

- Run the policy + test gates; canonical commands live in the
  [runbook registry](../../docs/guides/reference/runbook-registry.md) and
  [SSOT Reference Map](appendices/ssot_reference_map.md).
- Zero-skip rule for the default test matrix; opt-in suites are deselected, not skipped.
- Use diff coverage when gating changes ([SSOT Reference Map](appendices/ssot_reference_map.md)).

### Autonomous Execution (Agents)

- See [`rules/agents/autonomy.md`](../agents/autonomy.md) for defaults and
  [`docs/guides/reference/autonomous-execution.md`](../../docs/guides/reference/autonomous-execution.md)
  for the SSOT protocol.

### Key Thresholds (Quick Scan)

| Topic                                     | Threshold                                                                                   |
| ----------------------------------------- | ------------------------------------------------------------------------------------------- |
| Module size (prod/tests/scripts+examples) | 600/900, 800/1200, 800/1200                                                                 |
| Module split trigger                      | LOC > soft threshold OR `len(__all__) > 12` OR public classes > 2 OR public functions > 8   |
| Section dividers                          | required when a module has >= 2 content sections (excluding imports); line count irrelevant |
| Class group headers                       | class >200 LOC                                                                              |
| Coverage                                  | line 95%, branch 90%, critical paths 100%                                                   |
| Complexity                                | CCN \<=10; inheritance depth \<=3                                                           |
| Optimize trigger                          | >10ms & >100 calls/s OR user latency >100ms OR memory >100MB & growing unbounded            |

Details: see [Layer 3: Context and Rationale](context_rationale.md) and the
[appendices](appendices/README.md).

---

## Non-negotiable

- Branch name must be `task/<task-id>`; commits on other branches are rejected.
- Staged paths must be a strict subset of `task.files` and `task.files` must be non-empty;
  untracked paths outside `task.files` are rejected.
- Auto-include is forbidden (`auto_include_unrelated=false`, `auto_include_untracked=false`).
- Shared files must declare a single `shared_file_owner_task_id`; only that task may commit those files.
- Task branches run scoped checks only; full CI required at merge into `dev`/MR.
- `master` accepts promotions from `dev` only; hosted CI rejects direct task/feature branches.

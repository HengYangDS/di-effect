# Examples Catalog Governance Plan

This document records the follow-up plan for the `examples/` subject. It keeps planning close to the
example owner surface without turning planning posture into another directory hierarchy.

## Authority

| Concern                  | Owner                                                                                                             |
| ------------------------ | ----------------------------------------------------------------------------------------------------------------- |
| Judgment and boundary    | [`../system/tao.md`](../system/tao.md)                                                                            |
| Public entrypoint lookup | [`index.md`](index.md)                                                                                            |
| Workflow inventory       | [`example_catalog.py`](../packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/example_catalog.py) |
| Contributor rules        | [`CONTRIBUTING.md`](CONTRIBUTING.md)                                                                              |
| Support commands         | [`reference.md`](reference.md)                                                                                    |

`examples/` has one physical owner surface. The catalog separates public modules, runnable
data-platform examples, default sweep examples, and e2e examples so docs and commands do not carry
competing hand-written inventories.

---

## Closed In This Pass

| Issue                                            | Resolution                                                                                                         |
| ------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------ |
| Default sweep used stale fluent `Injector` API.  | DI examples now register services through the current explicit `Injector.register(...)` API.                       |
| Workflow selections were duplicated.             | Default and data-platform workflows now consume the shared workflow catalog.                                       |
| Index coverage was hand-picked.                  | The index smoke test now requires every cataloged public Python entrypoint to exist and appear in `index.md`.      |
| Runnable and non-runner examples were mixed.     | `hot_path/pipeline.py` remains a public spec source, not a narrative runner; it is excluded from sweeps.           |
| Core examples retained old layer wording.        | The first public core batch now uses semantic subject wording and declares responsibility, usage, and boundary.    |
| Support prose leaked stale posture labels.       | Private runner output, provider defaults, pipeline DSL prose, and factor-scheduler prose now use current wording.  |
| Public docstrings were only partially shaped.    | Every cataloged public Python entrypoint now declares responsibility, usage, and boundary.                         |
| Some public runners returned implicitly.         | Public narrative runners now return explicit exit codes; payload examples continue returning deterministic data.   |
| Public code retained stale runtime idioms.       | Factory, marker, computation, and pipeline DSL runners now use current DI and local-runner contracts.              |
| Data-platform proof kinds were implicit.         | The catalog now splits payload runners, exit-code runners, opt-in e2e, and spec sources.                           |
| Data-platform public `main()` shapes were broad. | Public entrypoints now declare `dict[str, object]` payloads or `int` exit-code contracts.                          |
| Core and pipeline DSL proof kinds were implicit. | Public local smoke runners now classify as exit-code examples and declare `main() -> int`.                         |
| Catalog facts were parallel path tuples.         | `EXAMPLE_CATALOG` now records subject, leaf, proof kind, workflow lane, e2e, and boundary facts once.              |
| Index facts could drift from the catalog.        | `index.md` now carries a tested catalog projection block rendered from the structured catalog.                     |
| Notebooks were outside catalog governance.       | `NOTEBOOK_CATALOG` now records interactive references and tests their metadata, cleanliness, and wording.          |
| Notebooks retained old posture wording.          | Notebook text now uses current runtime-boundary and reference-answer wording rather than production/solution tone. |

---

## Follow-Up Plan

### Phase 1: Keep The Catalog Authoritative

- Treat `example_catalog.py` as the executable inventory owner for Python examples.
- Add every new public Python example to `PUBLIC_EXAMPLE_PATHS`.
- Add only fast narrative examples to `DEFAULT_EXAMPLE_PATHS`.
- Add runnable data-platform examples to `DATA_PLATFORM_RUNNABLE_EXAMPLE_PATHS`.
- Keep e2e examples behind explicit opt-in flags.
- Keep `PUBLIC_PAYLOAD_EXAMPLE_PATHS`, `PUBLIC_EXIT_CODE_EXAMPLE_PATHS`, and
  `PUBLIC_SPEC_SOURCE_PATHS` as the public proof-kind contract.
- Keep the `index.md` catalog projection block synchronized with `render_public_catalog_projection`.

### Phase 2: Normalize Public Example Shape

- Keep public module docstrings standardized around responsibility, usage, and support boundary.
- Replace old architecture posture wording with subject and proof wording.
- Keep private `_...` implementation modules out of public navigation tables.
- Ensure every new public runner returns a deterministic payload or exit code that tests can assert.
- Use `dict[str, object]` for payload runners, `int` for exit-code runners, and no `main()` for
  public spec-source modules.

### Phase 3: Tighten Data-Platform Semantics

- Keep data-platform proof-kind classification in `example_catalog.py` authoritative: payload
  runners, exit-code runners, opt-in e2e, and spec sources must stay disjoint.
- Review each data-platform leaf for one durable subject, one narrative README, and one proof path.
- Promote repeated helper behavior into `examples/data_platform/_runtime/` only when multiple leaves
  need the same implementation detail.
- Decide whether `hot_path/pipeline.py` needs a dedicated narrative runner or should remain only a
  projection-backed spec source.
- Keep provider execution, provider persistence, mutation, rollback, target engines, target
  schedulers, metadata portals, lineage systems, and model registries outside current support claims
  until a tracked adapter proof promotes them.

### Phase 4: Keep Notebook And Evidence Boundaries Closed

- Keep notebooks as interactive references, not workflow proof gates.
- Keep notebook metadata checks attached to `NOTEBOOK_CATALOG`.
- Keep notebook outputs and execution counts cleared in tracked files.
- Route all generated artifacts to repository root `var/` buckets.
- Record durable proof through `di-effect ...` commands and closeout evidence, not by checking
  runtime output into `examples/`.

---

## Proof Closure

Use these commands as the closeout surface for examples work:

```bash
di-effect repo workflow examples
di-effect repo workflow data-platform examples
di-effect repo workflow data-platform golden-path
di-effect repo openspec official validate --all
di-effect repo openspec check live-spec-diff
di-effect repo openspec check change-completeness
```

`di-effect repo workflow data-platform examples --include-e2e` is an opt-in integration proof. It
requires the optional e2e dependency set and local services declared by the quant daily pipeline.

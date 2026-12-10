# Design: Layer Direction Acceptances

## Context

`openspec/specs/layer-direction/spec.md` holds two requirements and seven scenarios, none with an
acceptance line. Three import-linter contracts carry the rules today: `product-layers` (the edges
between the nine distributions), `core-layers` (the five DR-0002 layers inside `di-effect-core`),
and `no-removed-distribution` (a forbidden-module list of 26 names). `nox -s imports` runs them.
No test in `tests/unit/repository/` read the contract file or exercised the check before this
Change.

## Goals / Non-Goals

Goals: every scenario names a test that fails when its clause is broken; the contract file stays the
single source of the package edges; the proof's existing `tests` session runs them, with no new tool.

Non-goals: replacing import-linter, moving the contracts, changing any declared edge, or removing
product code the scenarios expose.

## Decisions

### D1 — Each test derives the package edges from the contract

The tests read `.config/checks/import-linter/import-linter.toml` for the product layers and the
forbidden names, and scan `packages/*/src` with `ast`. A test asserting the declared edges therefore
fails when the declaration changes in a way the specification does not allow, and a test asserting
the tree fails when an import crosses a layer.

The five core layers are the exception, and deliberately so: they are asserted against a literal
`CORE_LAYERS` tuple in the test rather than read back from the contract. That is not a second source
of the edges; it is the specification's expectation, which the contract must equal, so that editing
the contract alone cannot weaken the rule. The two kinds of assertion answer different questions and
the test says which is which.

### D2 — The scenarios that say the check MUST fail name a test over a fixture tree

`an undeclared package import fails` and `an import of a retired package fails` are proved by writing
a package or module into a temporary directory, scanning it with the same helper, and asserting the
report names both the importer and the imported package. The helper is then the check under test; the
real tree is the case that must pass.

### D3 — The forwarding scan, and the eight shapes it keeps

`governed surface reuses the canonical owner directly` and `same-module wrapper chains still resolve
to the canonical authority` need a scan the repository did not have. The shape is: a module-level
function whose body is one `return` (or `return await`) of a call to a module-level name imported
from another module, whose arguments are exactly its own parameters in order, including `*args` and
`**kwargs`. A function of that shape is *shared* when another module imports it; the rule is about a
second shared passthrough wrapper, so a private same-module helper is not reported.

Measured on 2026-12-10 over `packages/*/src`, `examples/` and `tools/`, that leaves eight:

| Surface                                         | Function                          | Authority                                              |
| ----------------------------------------------- | --------------------------------- | ------------------------------------------------------ |
| `di_effect_stdlib/config/env.py`                | `get_env`                         | `config._env_values._get_env_value_typed`              |
| `examples/_runtime/output.py`                   | `example_output`                  | `di_effect_stdlib.logging.output.ConsoleOutput`        |
| `examples/.../_binlog_realtime/steps.py`        | `_select_daily_bars_zipper`       | `...events._select_zipper`                             |
| `examples/.../_binlog_realtime/steps.py`        | `_select_daily_bars_checkpoint`   | `...events._select_checkpoint`                         |
| `examples/.../_binlog_realtime/steps.py`        | `_select_fundamentals_zipper`     | `...events._select_zipper`                             |
| `examples/.../_binlog_realtime/steps.py`        | `_select_fundamentals_checkpoint` | `...events._select_checkpoint`                         |
| `examples/.../_binlog_realtime/steps.py`        | `_select_metrics`                 | `di_effect_data.cdc.state.metrics.compute_cdc_metrics` |
| `examples/.../_streaming/_micro_batch/steps.py` | `apply_stream_events`             | `di_effect_data.cdc.state.zipper.merge_cdc_events`     |

Each is in the contract's `[tool.layer_direction.forwarding]` table with its authority and its
reason; the test refuses an entry without a reason, an entry whose authority the tree does not
define, and a shared shape that is not listed.

### D4 — What the scan does not see, and why

The scan reads module-level functions in the three surfaces the scenario names. It does not report a
method, a nested closure, a call through an attribute (`return json.loads(text)`), or a forward that
reorders keyword arguments. Those are not the shape the scenario forbids — a shared module-level
wrapper that only renames its parameters — and reporting them would fill the allowlist with ordinary
adapter code. This boundary is a judgement, and a later Change may extend the scan if a method-shaped
passthrough becomes the problem.

### D5 — The dependency scenario binds to a scan of static imports

`governed package metadata declares direct dependencies` binds to a new test that reads every
statically imported third-party root of each package and asserts a distribution it declares provides
it. The existing `test_vendor_imports.py` covers only the modules loaded by name; a static import was
invisible to it, and the scenario is about a direct import. On 2026-12-10 the scan finds no
undeclared root: the one third-party import under a package, `httpx` in `di-effect-governance`, sits
under `TYPE_CHECKING` and is loaded by name from the `openmetadata` extra.

## Risks / Trade-offs

- The forwarding scan can report a legitimate adapter as a forwarded wrapper. The allowlist bounds
  it, and the fixture that must trip the scan proves the scan still sees the shape.
- A test that reads the contract file breaks when import-linter's schema changes; the Change reads
  only the three ids it uses and asserts each contract's `type`.
- The core-layer redefinition clause — "package or tool surfaces MUST NOT redefine those semantic
  layers" — is not machine-checked. `docs/architecture/architecture-layers.md` restates the model as
  documentation, and a scan that refused it would refuse the page that explains the rule. The test
  checks the contract against the specification; the clause about other surfaces stays a review
  matter, recorded here rather than silently bound.

## Review

An independent review read the whole Change before the archive and found eleven things: five of them
blocking, answered in code; six advisory, answered here or in the tests. The answers are in
`tasks.md` §4.

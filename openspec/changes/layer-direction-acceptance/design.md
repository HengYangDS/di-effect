# Design: Layer Direction Acceptances

## Context

`openspec/specs/layer-direction/spec.md` holds two requirements and seven scenarios, none with an
acceptance line. Three import-linter contracts carry the rules today: `product-layers` (the edges
between the nine distributions), `core-layers` (the five DR-0002 layers inside `di-effect-core`),
and `no-removed-distribution` (a forbidden-module list of 26 names). `nox -s imports` runs them.
No test in `tests/unit/repository/` reads the contract file or exercises the check.

Reading the tree on 2026-12-10 found no test that would fail if `product-layers` lost a layer, if a
package imported a retired distribution, or if a shared forwarding wrapper were added.

## Goals / Non-Goals

Goals: every scenario names a test that fails when its clause is broken; the contract file stays the
single source of the edges; the proof's existing `tests` session runs them, with no new tool.

Non-goals: replacing import-linter, moving the contracts, or changing any declared edge.

## Decisions

### D1 — Each test derives its subjects from the declared contract

The tests read `.config/checks/import-linter/import-linter.toml` and scan `packages/*/src` with `ast`.
A test asserting the declared edges therefore fails when the declaration changes in a way the
specification does not allow, and a test asserting the tree fails when an import crosses a layer. The
alternative — restating the layer list in the test — would make a second source of the same fact.

### D2 — The scenarios that say "the check MUST fail" name a test over a fixture tree

`an undeclared package import fails` and `an import of a retired package fails` are proved by writing
a package/module pair into a temporary directory, scanning it with the same helper, and asserting the
report names both the importer and the imported package. The helper is then the check under test; the
real tree is the case that must pass.

### D3 — The forwarding scan, and the four shapes it finds

`governed surface reuses the canonical owner directly` and `same-module wrapper chains still resolve
to the canonical authority` require a scan the repository does not have. It is defined as: a function
whose body is one `return` (or `return await`) of a call to a module-level name imported from another
module, whose arguments are exactly its own parameters in order, including `*args` and `**kwargs`.
Measured on 2026-12-10 over the nine packages, it finds four:

| Module | Function | Target |
| --- | --- | --- |
| `di_effect_core/markers/spec.py` | `_value_key` | `keys.core.NameKey` |
| `di_effect_core/typing/type_hints.py` | `_resolved_type_hints` | `typing.get_type_hints` |
| `di_effect_data/quality/engines.py` | `run_builtin_checks` | `quality.definitions.run_quality_checks` |
| `di_effect_stdlib/config/env.py` | `get_env` | `config._env_values._get_env_value_typed` |

Each is retained deliberately: `type_hints` is a typed facade over a stdlib call whose signature it
narrows; the other three are the public name of one owner in the same distribution. The Change adds a
`[tool.layer_direction.forwarding]` table to the contract file naming each with its reason, and the
test fails when a fifth appears or a named one loses its reason. A rule enforced by a list that a
person must remember is the weaker form; the list is declared, and the test refuses a drift from it.

### D4 — What stays unbound

`package metadata declares direct dependencies` is enforced by `deptry` in `nox -s deps` and by
`tests/unit/repository/test_vendor_imports.py`, which checks the optional SDKs. Binding it honestly
means either duplicating that scan or extending it to every third-party root; this Change extends the
existing scan instead of adding a second one, and the acceptance line names the extended test.

## Risks / Trade-offs

- The forwarding scan can report a legitimate adapter as a forwarded wrapper. The allowlist bounds it,
  and a scan that reports nothing new is proven only by the fixture that must trip it.
- A test that reads the contract file breaks when import-linter's schema changes; the Change pins the
  reading to the three ids it uses.

## Review

An independent review is required before the archive, on the whole change.

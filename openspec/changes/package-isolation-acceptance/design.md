# Design: Package Isolation Acceptances

## Context

`package-isolation` describes the shape of the nine packages: their manifests, their package roots,
their optional vendor SDKs, their installation and versioning, their Python range and their
licence. The clauses are checked today by units spread over the repository: the manifest and
version tests in `tests/unit/di_effect_core/`, the vendor, licence, layer and interpreter-matrix
tests in `tests/unit/repository/`, and deptry as the `deps` session.

Seven of the twenty-five scenarios already named the test that falsifies them; eighteen had none,
seven of them the supply scenarios that move to `declared-supply`. Two requirements described
behaviour the repository does not have: `__all__ = []` on package roots, which `CONTRIBUTING.md` rule 3 forbids
and no `__init__.py` in the tree does, and prefix families as a whole-tree prohibition, which the
three families in the tree break and the rule that introduced it limited to touched code. The supply
requirement, five requirements' worth of scenarios with no test, concerns the lock, the tool pins and
the CI action pins rather than package shape, and the owner chose to move it to its own capability.

## Goals / Non-Goals

Goals: every scenario of `package-isolation` names a test that fails when its clause breaks, and
every named test runs in the proof's `behavior` gate. The two restated requirements state what the
repository holds and what it enforces, with the exception declared where the test can read it.

Non-goals: moving the three prefix families, anyone's import paths changing, refreshing the lock,
the tool pins or the CI action pins, and adding tests for `declared-supply`.

## Decisions

### D1 — The prefix families are a declared ratchet, not a whole-tree prohibition

The requirement keeps its subject: a multi-file concept owns `<concept>/`, and a newly added or
touched concept does not stay in `<concept>_<role>.py` files. The three families already in the tree
are declared with a reason and a removal condition, and the test fails on a family the declaration
does not name. The declaration lives in `tests/unit/repository/test_package_isolation.py`, beside
the check that reads it: the rule's only consumer is that test, and a repository manifest would add
a second carrier of one fact.

The declaration is:

| Directory (under `packages/*/src/`)   | Family       | Members                                                      | Why it stays                                                                                                                                         | Removal condition                                                                                                                           |
| ------------------------------------- | ------------ | ------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| `di_effect_core/runtime/fingerprints` | `filesystem` | `filesystem_content`, `filesystem_paths`, `filesystem_stats` | One concept, split by what it reads from the file system; twelve test cases in one test module and three packages import the three modules directly. | The concept is next migrated, in a Change that moves its callers: to `filesystem/content.py`, `filesystem/paths.py`, `filesystem/stats.py`. |
| `di_effect_data/artifacts`            | `data`       | `data_api_contract`, `data_asset`                            | Two independent artifacts that share the word "data", which names their subject rather than a concept they form.                                     | Either module's subject moves under a concept it belongs to; the pair is then renamed apart.                                                |
| `di_effect_data/platform`             | `target`     | `target_architecture`, `target_topology_boundary`            | One selected target and the readiness record derived from it. The record imports the architecture module.                                            | The pair is next migrated, together, to `target/architecture.py` and `target/topology_boundary.py`.                                         |

A family counts when two or more modules in one directory share a prefix before their first
underscore. The declaration is keyed by directory and family, and the check compares the set the
tree holds with the set declared, so a fourth family, or a declared family whose members changed,
fails it.

### D2 — The boundary clause states what the rule holds

`<concept>/__init__.py` holds no code: no public name, no `__all__`, no re-export. The test parses
every `__init__.py` of the packages and refuses a statement other than the module docstring, which
`CONTRIBUTING.md` rule 3 requires a new one to carry. A second test reads every package-root
`from <root> import <symbol>` in the packages, the tests, the examples, the tools and the Python
blocks of the Markdown documents, and refuses a name the root does not define as a module. The
tree holds none today; the scenario for `di_effect_core.computation` and the clause about
package-root aliases both name this test.

### D3 — Each missing clause gets the cheapest test that falsifies it

- **Duplicate requirements.** Parse each manifest's base dependencies and each extra's list
  separately, as `packaging.Requirement`, and refuse the same `(name, specifier, marker, extras)`
  twice in one list. A name that appears in the base and in an extra is allowed: that is how an
  optional dependency is also available to everyone. The clause about distinct markers is falsified
  by applying the same key to a marker pair that differs: two entries that differ only in their
  marker are not duplicates, and the test's own assertion on such a pair proves the key keeps it.
  `taplo` owns the file's layout, not its dependency order; the check refuses duplicates only, which
  is the rule the requirement states.
- **Install alone.** One package is installed with `uv pip install --offline` from its directory
  into a fresh environment outside the workspace, resolved from the local cache, then every module
  under its import root is imported in that environment. Offline keeps the test to what the lock
  already holds, and naming the package's directory rather than the workspace keeps its declared
  dependencies the only ones that arrive with it. The test is parametrized over all nine packages.
  Each package is built to its own wheel with `--no-sources`, because the workspace maps every
  internal name to a member directory and an install of that directory would resolve the name there
  instead of through the package's own declaration. The wheel's own METADATA gives the internal
  distributions it requires, and the test installs the package with exactly those and `--no-deps`:
  a third-party dependency comes from the environment that runs the test, which carries every one
  of them as a requirement of the test group, so an import that reaches one proves the package
  declares it, and an internal requirement the manifest omits is not installed and fails the
  import. The test then refuses a distribution that arrived from a directory.
- **Undeclared import.** `deptry` on a scratch package that declares itself and imports a
  distribution it does not declare must exit non-zero and name the import. The session `deps` runs
  deptry on every package, and the proof's gate
  `dependency-declarations` runs the session; this test proves the check itself refuses.
- **Python range.** Each manifest's `requires-python` and the built metadata's `Requires-Python`,
  parsed as `packaging.specifiers.SpecifierSet`, equal `>=3.14,<3.15` in meaning.
- **Missing interpreter.** `nox` with `session.python` naming an absent interpreter and
  `error_on_missing_interpreters = True` must fail and name the version.
- **Changelog.** `CHANGELOG.md` carries a `## [X.Y.Z] - <date>` heading for the version in
  `VERSION`.
- **Built licence.** Each package is built to a wheel, and the wheel's own metadata carries
  `License-Expression: Apache-2.0` and no free-text `License` field, which reading an installed
  distribution could not distinguish.

### D4 — The supply requirement moves unchanged

`declared-supply` takes the requirement and its seven scenarios verbatim, with a Purpose of its own,
from an ADDED delta that also carries the Purpose; the archive keeps it. It joins no `BOUND` yet, so
its scenarios carry no acceptance line; the Change that binds it adds the capability and the tests
together, with the lock refresh its scenarios need. `package-isolation` removes it with the reason
and the migration recorded in the delta.

## Risks / Trade-offs

- **A process-spawning test in the proof.** Three new tests start a subprocess (`uv`, `deptry`,
  `nox`). Each is bounded to a few seconds and offline, and each runs inside the `behavior` gate
  where the proof's own environment already holds all three tools as the `test` and `check` groups
  declare them. The design accepts the cost because the clauses are "a check refuses" and "a package
  installs", which only a starting process can falsify.
- **The prefix declaration can grow stale.** It names each family's members, so a member added to a
  declared family fails the check until the declaration is updated; that is the ratchet working,
  and the removal condition is written beside it.
- **Offline install reads the cache.** On a host whose uv cache lacks the locked wheels the install
  fails; the proof syncs the locked environment before running the tests, and the test names the
  package directory so uv resolves from the lock's own records.

## Migration Plan

None: no import path changes and no file moves. The delta's REMOVED requirement moves to
`declared-supply` in the same archive commit.

# Contributing

How to set up a checkout, check a change, follow the conventions of the code, and propose and land a
change.

## Set up

You need mise. `.config/mise/config.toml` pins the tools and defines the three tasks used below.
From the checkout root:

```bash
mise install --locked
mise run bootstrap
```

- `mise install --locked` installs the pinned tools: Python, uv, gitleaks and ETHOS.
- `mise run bootstrap` creates `.venv` from `uv.lock`, with every package and the test and check
  tools.

If your shell does not activate mise, run a pinned tool through it, for example
`mise exec -- ethos status --json`.

## Check a change

```bash
mise run fix
mise run check
```

- `mise run fix` runs the Nox session `fix`: it applies Ruff's safe fixes and formats the Python
  files.
- `mise run check` runs four Nox sessions: `lint`, `imports`, `deps` and `tests-3.14`.

Run one session with `uv run --frozen python -m nox -s <session>`.

| Session      | What a pass proves                                                                                               |
| ------------ | ---------------------------------------------------------------------------------------------------------------- |
| `lint`       | Ruff reports no lint finding and no unformatted file.                                                            |
| `imports`    | Every package imports only from the layers below it, and none imports a removed distribution.                    |
| `deps`       | The dependencies each package declares match the imports in its source.                                          |
| `types`      | ty reports no type error in the source of any package.                                                           |
| `tests-3.14` | The test tree passes on Python 3.14, the only supported version.                                                 |
| `coverage`   | Coverage of the package source, statements and branches together, is at least 95 percent.                        |
| `audit`      | No locked requirement has a known advisory, apart from the exceptions in `.config/checks/pip-audit/policy.toml`. |
| `services`   | The connectors, the quant daily example and the OpenTelemetry plugin work against started services.              |
| `ducklake`   | The DuckLake acceptance, the two-process write conflict included, runs against a catalog the session creates.    |

- `coverage` combines the data of the `tests-*` sessions, so run those first.
- The `tests-*`, `coverage`, `audit` and `ducklake` sessions write their reports to
  `build/runtime/work/nox/<session>/`.
- `ducklake` needs no service: it creates a SQLite catalog and a data directory under its report
  directory, names both in `DI_EFFECT_DUCKLAKE_CATALOG` and `DI_EFFECT_DUCKLAKE_DATA`, and runs
  every module that skips without them. It needs the DuckDB and PyArrow extras, which its dependency
  group installs.
- `services` needs a Docker daemon. It starts the Compose stacks under `tools/integration` and
  `tools/observability` on free ports, runs `tests/services/connectors`, `tests/services/e2e` and
  `tests/services/telemetry`, and removes the stacks. The service tests run by hand and in the
  weekly scheduled check on this host (DR-0111); the proof does not run them.
  `nox -s services -- tests/services/openmetadata` starts the OpenMetadata stack under
  `tools/openmetadata` and runs the catalog and lineage tests.
  `nox -s services -- tests/services/gateway` builds the gateway image from `tools/gateway` and
  runs the gateway container test. `nox -s services -- tests/services/governance` starts the
  Zitadel stack under `tools/governance` and runs the governance-chain test, and
  `nox -s services -- tests/services/heavy/test_governance_provisions.py` runs the team-provisions
  test against DolphinDB, OpenMetadata and the OrbStack Kubernetes cluster.
- The settings of each tool are under `.config/checks/<tool>/`.

`mise run check` leaves out `types`, `audit`, `coverage`, `services` and `ducklake`. Run them before
you propose a change to package code.

To run the tests of one package while you work, name its directory:

```bash
uv run --frozen python -m pytest -c .config/checks/pytest/pytest.toml --rootdir=. tests/unit/di_effect_core
```

That is a quick first step. It does not replace the sessions.

Fix the cause of a failing check. Do not add an ignore, silence a warning, lower the coverage floor
or skip a test to make it pass.

ETHOS formats the files that Ruff does not. `ethos lane format --check <path>` reports drift in the
files a formatter owns, Markdown, TOML, YAML and JSON included; an active Change's own files are
among them. A path whose carrier owner does not format answers `source_format_other_owner` and
names that owner and its check: for an active Change's `.openspec.yaml`, the owner is
`official-openspec` and the check is `ethos prove --gate openspec --json`.

`system/surfaces.toml` declares the environment variables that the packages read with `os.environ`
or `os.getenv`, and the host executables they run. Add a new name there before the code that reads
it. ETHOS takes the names from the last commit: `ethos lane format --apply` and
`ethos lane prewrite --patch` refuse a file that reads a name that commit does not declare.

`.github/workflows/ci.yml` is generated from the parameters in `.config/ci/`. Do not edit it.
Change the parameters, then run `ethos lane project`: it previews the regenerated file as a patch,
and its `--apply` form writes it. `ethos lane project --check` reports drift.

The CI workflow runs the full proof on both its runners, `ubuntu-24.04-arm` and `macos-latest`.
ETHOS gives a proof gate no host condition, so a gate declared in `.ethos/profile.toml` must be
satisfiable on both runners; a gate that needs a host service such as a running Docker daemon
fails the CI of a runner without it (DR-0111).

## Conventions

The code follows twelve conventions. Each entry says what the code does and what checks it. The word
"convention" means that no check enforces the entry, so keep to it by hand.

One bound needs no entry: the ETHOS commit hook refuses a code file with more than 500 lines of
code. Blank lines, comments and docstrings do not count.

1. **Module docstring.** A package module starts with a docstring: a one-line summary, then the
   labels `Responsibility:`, `Usage:` and `Boundary:`. `lint` requires a docstring in every public
   module. The labels are convention; for the examples in the catalog,
   `tests/integration/examples/test_examples_index.py` checks them.
2. **Section banners.** A banner is three comment lines: a rule of `=`, the section name, a rule.
   The names form a closed list, and a module uses the ones it needs in the listed order.
   Convention.
   - Package and example modules: `Imports`, `Type Checking`, `Types and Constants`, `Exceptions`,
     `Definition Bindings`, `Protocols`, `CLI`, `Public API`, `Private Helpers`, `Module State`,
     `Main`, `Entrypoint`.
   - Test modules: `Imports`, `Type Checking`, `Test Data`, `Fixtures`, `Fakes`, `Public API`,
     `Private Helpers`, `Tests`, `Module State`.
3. **Imports and package roots.** A package `__init__.py` holds no code. A new one opens with a
   one-line docstring that states the package's purpose: the ETHOS commit hook refuses one without a
   docstring. Import a name from a module, never from a package root, one name per `from` line. No
   module defines `__all__`, uses a star import, or only passes on the names of another module. A
   module whose name begins with an underscore is private to its package, and no other package
   imports it. `lint` enforces one name per line and reports a star import. The rest is convention.
4. **Value objects.** A class that holds data is an `attrs` class. No package imports `dataclasses`.
   Convention.
5. **Results and errors.** An expected failure is a returned `Failure`, not an exception;
   `Result[E, T]` names the error type first. A framework error raises a subclass of
   `di_effect_core.exceptions.base.Error`. `Effect.run` and `Injector.run` return a `Result`. A
   marker says how a parameter is filled: `Inject[T]` for an injected dependency, `Param[T]` for an
   argument passed at call time, `Value[T]` for a named value, `ConfigKey[T]` for a configuration
   value. `Lazy[T]` defers a dependency and so breaks a cycle; an unbroken cycle raises
   `DependencyCycleError`. The tests under `tests/unit/di_effect_core/` check what `run` returns,
   the markers and the cycle error. Which of the two channels a new failure uses is convention.
6. **Python versions.** The packages support Python 3.14 alone, the range `>=3.14,<3.15`. They use
   the standard library directly, with no version check and no backport import. Checked by
   `requires-python` in each package manifest, by Ruff's `py314` target in `lint`, and by the
   `tests-3.14` session.
7. **Tests.** Tests live under `tests/unit/`, `tests/integration/` and `tests/property/`, in a
   directory named after the package or subject under test. `tests/benchmarks/` holds the benchmarks
   and `tests/services/` the tests that need a started service, the end-to-end test of the quant
   daily example among them; a default run leaves both out. A test is a module-level `test_*`
   function, not a method of a class. A default run skips no test: an optional test is deselected,
   not skipped. Property tests run only with `DI_EFFECT_PROPERTY_TESTS=1`.
   `DI_EFFECT_SNAPSHOT_UPDATE=1` rewrites the snapshots under `tests/snapshots/`. Convention: no
   check enforces the layout, the function form or the zero skips.
8. **Layering.** `.config/checks/import-linter/import-linter.toml` is the contract. From top to
   bottom: `di_effect_cli` and `di_effect_orchestration`; `di_effect_data`; `di_effect_adapters`,
   `di_effect_governance`, `di_effect_observability` and `di_effect_test`; `di_effect_stdlib`;
   `di_effect_core`. A package imports only from the layers below it, and packages in one layer do
   not import each other. Checked by `imports`.
9. **Complexity.** `lint` refuses a function whose cyclomatic complexity is above 10; the doctor
   commands of `di-effect-cli` are exempt in the Ruff carrier.
10. **Optimisation.** Optimise only with a profile that shows one of three things: a function that
    takes more than 10 ms and runs more than 100 times a second, a latency above 100 ms that a user
    sees, or memory above 100 MB that keeps growing. Convention.
11. **Packaging.** Every package reads its version from [`VERSION`](VERSION) and requires each
    di-effect package it depends on at that version or later. The build writes that floor: every
    manifest names the hatchling hook
    [`packages/di-effect-core/hatch_build.py`](packages/di-effect-core/hatch_build.py), and writes
    its requirements on di-effect packages without a version, which the hook checks. Within a
    package no requirement appears in two extras, and `all` names the other extras instead of
    repeating their requirements. `di-effect-governance` leaves `openmetadata` out of `all`, because
    the root manifest declares it in conflict with the `boto3` extra of `di-effect-adapters`. The
    root [`CHANGELOG.md`](CHANGELOG.md) is the only changelog. No manifest declares project URLs,
    keywords or classifiers: they are added to all nine packages at once or to none.
    `tests/unit/di_effect_core/test_package_versions.py` checks the version rule, and
    `tests/unit/repository/test_workspace_floors.py` checks the hook. The `test_package_extras.py`
    tests check `all` for `di-effect-data` and `di-effect-governance`, and
    `tests/unit/di_effect_core/test_optional_extras.py` checks it for `di-effect-core`. No module
    imports an optional vendor SDK with an import statement outside a type-checking block. A package
    loads its optional dependencies through its own registry, whose tests check each record against
    the package's manifest, or by a literal name, which belongs to a distribution that the package
    declares; every extra has a record in the package catalog of `di-effect-core`.
    `tests/unit/repository/test_vendor_imports.py` checks the import statements, the literal names
    and the records. The rest is convention.
12. **Examples.** `examples/example_catalog.py` lists the public examples. One that reports by exit
    code has `main() -> int` and ends with `raise SystemExit(main())`. A payload example has
    `main() -> dict[str, object]`. `tests/integration/examples/test_examples_smoke.py` runs every
    example in the catalog that needs no service and requires exit code 0.

Four more things hold when you change package code:

- Put code in the package that owns its subject. [packages/README.md](packages/README.md) says what
  each package owns.
- Read the [decision records](docs/decisions/README.md) that cover the code before you change public
  behaviour. For the core registry, scopes and map backend, start with
  [DR-0001](docs/decisions/dr-0001-immutability.md) and
  [DR-0029](docs/decisions/dr-0029-mapbackend-strategy.md).
- Change or add a test with every change in behaviour. The `coverage` session fails below 95
  percent.
- The packages hold no deprecated or compatibility module. When you rename or remove something,
  change its callers.

## Documentation changes

Documents are plain Markdown, read in the repository. They hold no Sphinx or MyST directive.

A page under `docs/` starts with YAML front matter that holds four fields: `subject`, `role`,
`state` and `relations`. The ETHOS document contract states their values and the rules for an index
page and a decision record. `ethos status --json` lists that contract as the source with the role
`documentation`.

## Propose and land a change

1. Describe a change in behaviour as an OpenSpec Change: a directory `openspec/changes/<name>/` with
   `proposal.md`, `design.md`, `tasks.md` and the changed requirements under `specs/`.
   [`openspec/config.yaml`](openspec/config.yaml) states the rules for each file. Accepted
   requirements live in `openspec/specs/<capability>/spec.md`.
2. ETHOS admits each write, proves the change and lands it. Run `ethos status --json` in your
   checkout. It reports the state of the checkout, the gaps and the next command to run.
3. Read the rules in the documents installed with ETHOS, not here. The result of
   `ethos status --json` names them:
   - `governance_context.agent_guidance` gives the path of the ETHOS guide and, under `sources`, the
     documents for rules, commands, documentation and release.
   - `governance_context.official_openspec.base_command` is the OpenSpec command to run.
   - `data.commit_policy_enforcement.declaration.subject_pattern` is the pattern a commit subject
     must match.
4. A Change that changes code has one independent review of its whole change before it is
   archived. The reviewer has not seen it: a fresh agent session or a review tool such as `ocr`.
   It goes only to a model service already agreed for this repository. Answer its findings in
   code or in the Change's design before `ethos lane archive-change`. A review before every proof
   is not required.
5. Before you archive the Change, run the checks a full proof would otherwise be the first to make:
   - `ethos lane format --check <path>` on every file the Change touches that Ruff does not format,
     the Change's own files included. A path whose carrier owner does not format, such as the
     Change's `.openspec.yaml`, answers `source_format_other_owner` with that owner's check as the
     next action: `ethos prove --gate openspec --json` for `.openspec.yaml`. `config-quality`
     refuses a second trailing newline and `source-format` refuses any drift from the file's
     formatter, and `mise run check` runs neither gate.
   - `uv run --frozen python -m nox -s audit` after a change to the lock, a package's dependencies
     or `.config/checks/pip-audit/policy.toml`. `dependency-audit` refuses a record that matches no
     finding, and `behavior` and `ducklake-acceptance` wait behind that gate.
   - `mise run check`, for the code.

   The `static` gate runs its own Ruff with `--isolated` and `--ignore-noqa`, so neither this
   repository's Ruff settings nor a `# noqa` comment reaches it.

6. Deliver it from the main checkout, not the lane. The closeout there moves `main` to the accepted
   head as well, and the publication carries both refs. Readiness prints one of them: `dev` in the
   main checkout, the proposal branch in the lane. Name `main` beside `dev`, as the block below does.

From the main checkout, in this order:

```bash
ethos land --closeout --apply --authorize --expect-head <accepted> --candidate-head <candidate>
ethos publish --expect-head <head>                    # readiness
ethos publish --ref refs/heads/dev --ref refs/heads/main --probe-remote --expect-head <head>
ethos publish --receipt <path> --receipt-sha256 sha256:<digest> --apply --authorize \
  --expect-head <head>
```

The last two are the `publish.probe` and `publish.apply` forms that readiness reports; the probe's
own `next.argv` carries the receipt path and digest the apply takes. A publication that did not apply
pushes nothing and starts no pipeline, so read its exit before you wait for one.

## Close a work lane

Landing and publishing leave the lane's worktree as it was, so the ignored residue of the work is
still there when the lane is retired. `ethos lane retire landed` refuses that residue
(`retirement_content_review_required`), and it refuses a `.git` directory anywhere below the lane
(`retirement_nested_repository`). A test run can leave the second one: pytest's `--basetemp` is
under `build/runtime/work/nox/`, and a test that builds its own repository leaves a `.git` inside
it.

To close the lane:

1. Copy the proof out first: the lane's `build/evidence/ethos/proof-<head>.log` belongs in the main
   checkout's `build/evidence/ethos/`. Retirement removes the worktree and every ignored file in it,
   and the proof wrote there.
2. Preview the retirement without `--apply`, and read every path it names.
3. Remove those paths. The usual owners are `build/` and `.venv`; the Nox basetemp under
   `build/runtime/work/nox/` holds the nested `.git` directories.
4. Retire again. If it still refuses content you mean to keep, `ethos lane retire abandon` derives a
   receipt for that reviewed content, which you apply with `--receipt`, `--receipt-sha256` and
   `--authorize`.

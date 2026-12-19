# Design: Rewrite Reverse-Patch Tests as Positive Contracts

## Context

The owner's rule of 2026-12-19 (shared rules, "Positive contracts and minimal verification") says
a positive contract asserts the complete accepted set by equality, a precise allowlist, a positive
equality or a declarative list, and that stacking per-item assertions that an old name, file,
configuration or behaviour is absent is a reverse patch. The rule applies to tests as well as to
code and configuration. This Change changes tests only; no package code, configuration or
behaviour changes, so each rewritten test keeps the guarantee its predecessor held and states it
over the accepted set.

The classification used for every candidate: rewrite when the assertion's subject is a named
retired artifact (attribute name, CLI option or command, file path, import string, `__all__`, a
forbidden list, or an old call shape). Keep when the absence is the specified output of an action
on given input, or a live boundary between modules that still exist; the sections below name each
kept item and its reason.

## Goals / Non-Goals

- Goal: every reverse-patch assertion in the repository's tests states the accepted set instead.
- Goal: the rewritten checks fail when the accepted set changes, so each still catches a
  regression that the old assertion caught.
- Non-goal: changing package source, public behaviour, the import-linter contract file or its
  configured gate.
- Non-goal: rewriting boundary guards between live modules that name no retired artifact.

## Decisions

### D1. CLI option sets come from the Cyclopts app

`test_doctor_app.py` asserts the root commands and the `doctor` subcommands by equality already.
The new check reads each leaf command's `assemble_argument_collection()` and asserts every
declared name of every argument, including aliases and negative forms, equals the listed set:
`doctor plan` has fifteen names, `doctor graph` ten, `doctor plugins` eight, and `init` six. The
root argument collection is asserted by equality too: the global `--log-json` option and its
negative form, plus the `TOKENS` argument. A generic unknown option and an unknown command are
still asserted to exit 2 with empty stdout, as the usage-error boundary over any input outside
the declared sets. The old parametrisation over the four retired configuration spellings is
removed; `test_doctor_init_command.py` drops its four retired option names for the same reason.
Rejected: scanning `--help` text for option strings, which depends on formatting and would need
its own negative assertion.

### D2. Module namespaces are closed sets

Where a test asserted that one or two retired attributes are absent, it now asserts the module's
complete namespace by equality: `sorted(vars(module))`, including its imports, its private helpers
and its dunder entries, so a new public or private name, an `__all__` declaration or a re-export
fails the equality. The equality names each module's complete namespace; the functions defined in
each module are: `di_effect_core.concurrency.asyncio` has `get_event_loop_safe` and
`get_loop_resource`; `di_effect_core.runtime.maps.backend` has its seven selection names;
`di_effect_stdlib.config.sources.core` has `build_config_sources`;
`di_effect_stdlib.config.loaders.dispatch` has `build_config_loaders` and `load_config_file`;
`di_effect_core.runtime.di` exposes `di`, whose public attributes are `injectable` and `pure`;
`di_effect_cli.resources.cli.registry` has `main` and `run`; `di_effect_stdlib.casting.parse` has
its five parse helpers. A new name in one of these modules fails the equality, which is the
point: the namespace is declared here.

### D3. Package roots are declaration-only by structure

The reload and constants tests asserted `"__all__" not in vars(module)` on package `__init__`
modules. The live requirement is the declaration-only package root: `<concept>/__init__.py` holds
only a docstring. The tests assert that every statement in the package root's AST is a string
expression, through one helper `is_declaration_only_module` in `tests/_factories.py`. This is the
positive form of the same rule and also fails on any other code added to a package root.

### D4. Workspace packages are the allowlist for internal imports and distributions

`test_layer_direction.py` read the `forbidden_modules` list of the import-linter contract
`no-removed-distribution` and scanned governed surfaces and README import lines for those names.
The rewritten check derives each package's import root from its manifest's `[project].name` and
asserts `src/<root>` exists; every `di_effect_*` import root in `packages/*/src`, `examples` and
`tools`, and in README import lines (`import a, b`, `from a import b` and
`importlib.import_module("a")`), must be one of those roots. This is strictly stronger than the
retired-name list: an internal root that never existed fails too. The synthetic test writes a
module importing an internal root outside the workspace packages and asserts the checker reports
it; a non-internal root is ignored.

`test_package_isolation.py` read the same contract to find manifests that declare a removed
distribution. The rewritten check collects every internal distribution (a canonical name starting
`di-effect`) declared in the root manifest and the package manifests, across `project.dependencies`,
`project.optional-dependencies`, `dependency-groups` and `build-system.requires`, and asserts
each is one of the workspace distributions derived from the package manifests.

The import-linter contract `no-removed-distribution` stays as configured: decision records name it
as the static gate, and removing it is a configuration change outside a test rewrite. Its tests
no longer depend on its forbidden list, so the contract and the tests no longer share one source
of truth for what is accepted.

### D5. The projection package is closed over its files and its importers

`test_mapping.py` checked that the old aggregate module `normalize/projection.py` does not exist
and scanned source text for one forbidden import form. The rewritten check asserts the package
directory's recursive file set, excluding `__pycache__`, equals `__init__.py` and `mapping.py`,
its `__init__.py` is declaration-only, and every import under `di_effect_core.normalize.projection`
in `packages/` and `tests/` names `di_effect_core.normalize.projection.mapping`, the one allowed
module. Imports are parsed from the AST with relative imports resolved and `from <parent> import
projection` included, so an import from the package root or any other submodule fails.

### D6. Optional dependency probes are stated by their registry source

Eight tests scanned module text for `optional('...')` calls. The live rule is that a module takes
its optional-dependency facts from its package registry. One helper `registry_probe_sources(path)`
in `tests/_factories.py` parses a module and resolves its imports, including relative imports,
aliases, star imports and attribute calls such as `registry.optional(...)`. It finds every call
to `optional` or a name ending in `_optional_dependency` and requires the first argument to
resolve to a constant of a module whose last component is `registry`, then returns the set of
those registry modules. Each test asserts that set by equality for its listed modules, for example
`di_effect_cli.console` draws from `di_effect_cli.presentation.registry`, and
`di_effect_data.quality.engines` draws from the quality and data runtime registries. The helper
raises when a probe call takes anything else, so a literal package name fails. Test names stay as
they are because three of them are bound by the `data-platform` specification; their bodies now
assert the positive source.

### D7. Kept assertions and why

- `test_integration_registry.py` (data quality): the refusal of `"soda"` by
  `integration_descriptor` and `require_quality_dependency` is a boundary over an input the
  registry refuses, with the removal reason (CVE-2026-23528) as its message. The membership check
  becomes an equality on `integration_ids()`: `("dbt", "great_expectations")`.
- `test_unknown_integration_is_refused_by_its_id`: a refusal boundary over an unknown id.
- `test_doctor_formatters.py` (`"Config:" not in text` for an empty config payload): the
  specified output of formatting a payload with no config.
- `test_export_boundaries.py`, `test_provider_registry.py`, `test_stack_code_locations.py` and
  the notebook source-term guard: boundaries between modules and example surfaces that still
  exist in the tree. Their subjects are live edges or live constructs, not retired artifacts, and
  no retired name appears in them. They are left for a later Change if the owner wants those
  boundaries restated as allowlists.
- Filesystem absence after a refused or previewed write, and omitted columns or redacted tokens
  in formatted output: the specified result of an action on given input.

### D8. Specification deltas

The `layer-direction` requirement "Governed Runtime Capabilities Use Canonical Owners Directly"
and the requirement "Import Direction Follows Declared Contracts" restate the retired-namespace
and retired-package scenarios over workspace packages. The `package-isolation` requirement
"Packages Declare The Supported Python Range" restates the migrated-helpers scenario the same
way. Each MODIFIED block restates the requirement and scenario text positively, keeps the
original scenario names, and updates the acceptance names to the rewritten tests.

### D9. Remaining lines from the repository-wide positive-contract scan

The ETHOS positive-contract scan at base `77195d207` listed 29 lines in 17 files. Sixteen of them
were in files already rewritten under D1-D6. The remaining thirteen lines, in nine files, are
rewritten here so this Change closes the whole list:

- `test_declared_supply.py`: the lock's wheels for the fixture package are asserted by equality
  (`["probe_supply-2.0.0-py3-none-any.whl"]`), which also replaces the same-kind prerelease
  absence check.
- `test_integration_registry.py` (governance): the OpenLineage requirement equals
  `openlineage-python>=1.48.0`.
- `test_pipeline_ir.py` and `test_export_payloads.py`: the IR envelope keys equal the three
  emitted keys; the provider export payload's complete key set is asserted by equality; the
  compiled task's callable equals the compiled function's module and qualname.
- `test_graph.py`: the Mermaid node lines are asserted by equality (the scoped node renders as
  `request`), and `scope_distribution` equals its complete mapping.
- `test_pack_mutation.py`: a refused add leaves the tree equal to its prior set; a refused init
  leaves the empty tree; the pack manifest's key set is asserted by equality for both the TOML and
  JSON forms, without naming the retired `scripts_root` key.
- `test_archive_export.py` (heavy) and `test_export.py`: the published partition directories are
  asserted by equality against the closed days, both after a successful export and after a refused
  one.
- `test_dolphinscheduler_adapter.py`: the raw script equals the complete expected command string
  instead of checking substrings present and absent.

## Risks / Trade-offs

- A closed public-surface equality fails when a module gains a public helper; the failure names
  the surface and the test is updated with the helper. This is intended, and the alternative
  (checking a few absent names) would not notice new ones.
- `registry_probe_sources` resolves the registry module through the module's imports. A module
  that re-exports a registry constant through a non-registry module fails the helper until it is
  corrected to import from the registry.
- The forbidden list in `import-linter.toml` stays in configuration. The tests no longer read
  it, so the list is no longer the contract; the workspace allowlist is.

## Migration Plan

The Change touches tests only. Each rewritten test is run on the base tree and after the edit;
the new equalities are mutation-checked by changing one accepted item in a copy of the tree and
seeing the test fail. No data or configuration migration is required.

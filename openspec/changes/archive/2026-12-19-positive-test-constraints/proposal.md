# Proposal: Rewrite Reverse-Patch Tests as Positive Contracts

## Why

Many tests assert that a retired name, attribute, option, file, path or import string is absent:
`not hasattr(...)`, `"--config" not in output`, `"soda" not in integration_ids()`, a scan for a
forbidden import form, or a source-text search for an old call shape. Each such assertion names the
artifact it expects to stay gone, so it keeps retired names in the living test suite, passes when
the check itself breaks for an unrelated reason, and does not state what the code accepts instead.
The owner's rule of 2026-12-19 makes positive contracts the standard: a test states the complete
accepted set by equality, a precise allowlist, a positive equality or a declarative list, and when
something is retired the contract names the set that remains.

This Change rewrites those tests to state the accepted set, and keeps only the assertions whose
absence is the specified result of an action on given input, such as a refused identifier that
raises with its reason.

## What Changes

- **CLI surface.** The product command and option sets are asserted by equality through the
  Cyclopts app, including the `doctor` and `init` option sets; an input outside those sets is a
  usage error. The root-help test keeps its positive listing and drops the `--config` absence.
- **Module public surfaces.** Tests that checked retired attributes or namespaces by `hasattr`
  now assert each module's public own surface by equality: concurrency asyncio helpers, map
  backend selection API, config source builder, config loader dispatch, the `di` facade, the
  resources registry CLI module, and the casting parse helpers.
- **Package roots.** The reload and constants tests assert that each package `__init__.py` holds
  only a docstring (the declaration-only rule), instead of asserting that `__all__` is absent.
- **Workspace packages as the allowlist.** The import and manifest checks assert that every
  `di_effect_*` import root in the governed surfaces and every internal distribution declared in a
  manifest is one of the workspace packages under `packages/`, instead of scanning a forbidden
  list of removed names. A synthetic module importing an internal root outside that set is
  reported.
- **Projection package.** The test asserts the projection package's file set and the allowlist of
  modules imported from it, instead of checking that an old aggregate module is gone and scanning
  for one forbidden import form.
- **Optional dependency facts.** The tests that scanned module text for direct `optional('...')`
  calls now assert that each module's optional-dependency probe calls take their dependency ids
  from the package registry, by equality on the registry modules used.
- **Compiled source model.** The test asserts the model's field names by equality instead of
  checking two retired attributes.
- **Kept refusals.** The `soda` integration refusal keeps its reason assertions; its membership
  check becomes an equality on the complete integration id set.
- **Repository-wide scan lines.** The remaining thirteen lines the ETHOS positive-contract scan
  lists at the base commit become equalities: the lock's wheel set, the OpenLineage requirement,
  IR envelope keys, provider export payload keys, the compiled task callable, Mermaid node lines
  and scope distribution, refused-mutation tree listings, pack manifest keys, published archive
  partitions and the DolphinScheduler raw script.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `layer-direction`: internal import roots are stated as the workspace package allowlist, and the
  retired-package scenario becomes a non-workspace internal import.
- `package-isolation`: the migrated-helpers scenario states that internal imports and internal
  distribution dependencies name workspace packages.

## Impact

- Tests under `tests/unit/di_effect_cli/`, `tests/unit/di_effect_core/`, `tests/unit/di_effect_data/`,
  `tests/unit/di_effect_stdlib/`, `tests/unit/di_effect_adapters/`, `tests/unit/di_effect_observability/`,
  `tests/unit/di_effect_governance/`, `tests/unit/di_effect_orchestration/`, `tests/unit/repository/`
  and `tests/services/heavy/`, plus the shared helper `tests/_factories.py`.
- No package source, configuration or public behaviour changes. The import-linter contract file is
  unchanged; its tests no longer read its forbidden list.

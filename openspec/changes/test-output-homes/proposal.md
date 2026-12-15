# Proposal: Move Generated Output From `var/` to Its `build/` Homes

## Why

ETHOS's artifact topology names the homes of generated output: `build/runtime/tool-cache` for tool
caches, `build/runtime/work` for scratch and working state, `build/evidence` for machine-generated
evidence, `build/artifacts` for local build artifacts, and `.venv`. It denies generated files in
source trees such as `packages/`. `var/` is not among the homes.

di-effect still writes under `var/`, a convention older than that topology. The products default
their IR store, resource audit log, plugin cache, plugin snapshot and plugin scaffold to `var/`; the
examples write their artifacts and data map there; the test harness keeps Hypothesis's database
and its reports there; `packages/README.md` and the examples' guides tell contributors to use it.
Child interpreters that tests start in isolated mode write bytecode into the packages' source trees.

Retiring a lane then refuses this residue until each path is removed by hand; the last lane listed
43 entries, 42 of them from these writers.

## What Changes

- The products' default output paths move under `build/`, each to the home of its kind; every
  override variable and option stays as it is.
- `di-effect init` scaffolds a plugin under `plugins/<name>`: a scaffold is authored source, not
  generated output.
- The examples' default outputs, and the paths in the guides' snippets, move under `build/`.
- The test harness keeps Hypothesis's database, its reports and pytest-benchmark's storage under
  `build/`, stops bytecode in child interpreters, and runs the tests that depend on the working
  directory in their temporary directory.
- `packages/README.md`, the examples' guides, `tests/README.md`, `CONTRIBUTING.md` and the reference
  guides name the `build/` homes. `/var/` leaves `.gitignore` and the lint, format and link-check
  exclusions.
- `CHANGELOG.md` records the moved defaults.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None.

## Impact

- Product code: five modules of `di-effect-data` and `di-effect-cli`, default paths only.
- Examples: six modules and six guides.
- Tests: the harness, the tests that assert the moved defaults, one snapshot, and one new test
  module.
- Documentation and settings as listed above. No dependency or generated projection changes.
- A user who relied on a default path finds the output under `build/` after the upgrade; the
  override variables and options keep working.

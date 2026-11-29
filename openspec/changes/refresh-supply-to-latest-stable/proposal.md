# Proposal: Refresh The Supply To Its Latest Stable Releases

## Why

The repository owner directed on 2026-11-29 that the supply of ETHOS and of every repository it governs moves
to its latest stable releases, each repository in a lane of its own. Python stays on 3.12 to 3.14: 3.15 is not
a target. The ETHOS pin, and what its model generates, move only when the repository binds a new ETHOS release.

Releases are held for 24 hours before they are taken, as `minimum_release_age` in the Mise configuration and
`exclude-newer` in `pyproject.toml` already declare. The last refresh of `uv.lock` is older than several
releases that this age now admits.

## What Changes

- `uv` moves from 0.13.9 to 0.13.10 in the Mise configuration and its lock.
- The check tools pinned exactly in the group `check` move to their newest releases: `import-linter` 2.17,
  `ruff` 0.17.6 and `ty` 0.0.112. The newer `ty` reports one argument in `di_effect_core.serde.core` that it
  cannot narrow; a cast after the existing check answers it, with no change of behaviour.
- `uv.lock` is relocked so that each resolution of the workspace holds the newest release that its declared
  ranges admit at the 24-hour age: 74 packages change and one is added. No package's newest locked version
  is lower than before; one package is lower inside one resolution (next item).
- The extra `openmetadata` of `di-effect-governance` keeps its own resolution. `openmetadata-ingestion` 2.1.1.0
  pins `tabulate` 0.9.0, the ANTLR runtime 4.9.2 and `cached-property` 1.5.2, asks for `httpx` 0.28 and
  caps `sqlalchemy` below 2.1; its dependencies pin `sqlglot` 29.0.1 (`collate-sqllineage`) and cap `click`
  below 8.4 (`collate-sqlfluff`). That resolution holds those seven versions, the others the newest; there
  `sqlalchemy` moves from 2.1.9 to 2.0.58, the newest that the cap admits.
- `pyproject.toml` states beside the declared conflicts how the lock is refreshed, because a single
  `uv lock --upgrade` would give every resolution the versions of the `openmetadata` one. Its comments and
  the one in `di-effect-governance` on why `openmetadata` installs on its own now say which releases cap
  `boto3` (1.13.0.0 to 2.0.x; 2.1.x asks for `boto3>=1.43.101`, which the `boto3` extra's range admits) and
  drop the claim about the ANTLR runtime.

Not moved, because they are the newest stable releases already: Python 3.12.16, 3.13.18 and 3.14.10,
`gitleaks` 8.30.1, the build constraints `hatchling` 1.33.0 and `editables` 0.6, and the check tools `deptry`
0.25.1 and `pip-audit` 2.10.1. Not moved by this Change: the ETHOS pin and the files its model generates.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None: no requirement names a version of the supply, so `skip_specs: true` applies.

## Impact

- Published surface: none. The packages' declared dependency ranges do not change; the lock and the tool pins
  change what the repository's own checks, tests and pipelines run on. The one code line changes a type, not
  a value.
- Risk: a newer release may fail a gate. A package whose release fails one is held at the newest release that
  passes, by a constraint that names its reason, and the commit says so.
- Records: the design holds the comparison of the relock methods.

Owner: the repository owner. Next action: the light gates, the commit and the whole proof of this lane.

# Design: Derive The Version Floors Between Packages

## Context

See `proposal.md` for why and what. The facts below were read on 2026-11-30 at `dev` commit
`61edb12f7`.

- Version. `VERSION` holds `0.4.0`. Each of the nine manifests declares `dynamic = ["version"]` and
  reads it with hatchling's regex source (`[tool.hatch.version] path = "../../VERSION"`), and names
  the manifest and `VERSION` in `[tool.uv] cache-keys`.
- Floors. 18 requirements in eight manifests name another package of the workspace with
  `>=0.4.0`; `di-effect-core` has none. The root manifest's `[tool.uv.sources]` names the nine
  packages `{ workspace = true }`. `uv.lock` records each internal requirement as an editable source
  without a specifier, so it holds none of the floors.
- Checks. `tests/unit/di_effect_core/test_package_versions.py` compares the written floors with
  `VERSION` (`:85-93`), and the floors of the installed metadata (`:101-113`); `:77-82` asserts that
  the cache keys are the manifest and `VERSION`. deptry and 17 test modules read the requirement
  tables of the manifests statically, by name.
- Copies. The optional-package catalog of `di-effect-core` holds `di-effect-stdlib[logging]>=0.4.0`
  and its version `0.4.0` (`optional/_catalog/packages.py:101-106`); the registry test of
  `di-effect-observability` compares that text with the manifest's `stdlib` extra, and the extra's
  probe checks the installed version against it. The plugin scaffold of `di-effect-cli` writes
  `di-effect-core>=0.4.0` into a new plugin's manifest (`doctor/extensions/scaffold.py:86`), and
  `tests/unit/di_effect_cli/test_doctor_scaffold.py:82` pins it.
- Build. Hatchling is the backend of every package; uv pins it to 1.33.0 for the builds that it runs
  (`build-constraint-dependencies`). Hatchling runs a package's metadata hooks when the package has a
  dynamic field, after it has set the version, and refuses a field that a hook adds without its
  being dynamic; a hook that changes a field already written in `[project]` is accepted
  (`hatchling/metadata/core.py`, `ProjectMetadata.core`, 1.33.0).

## Goals / Non-Goals

Goals: the built metadata of each package floors each requirement on another package of the
workspace at `VERSION`, and nothing writes that floor by hand; the floor is tested where it is made.

Non-goals: raising the version (task 7.3 of `tooling-core-runtime-convergence`); a floor on a
package outside the workspace; the wording of DR-0020.

## Decisions

### 1. A build hook of the repository derives the floors (item 18)

`packages/di-effect-core/hatch_build.py`, hatchling's own name for a custom metadata hook, holds the
one hook. It runs in the build environment, not in a package, so `.gitattributes` gives it the role
`tooling`, as it gives `noxfile.py`, and the coverage of the packages does not measure it; its unit
tests load it by path. Every manifest names it in `[tool.hatch.metadata.hooks.custom]`:
`di-effect-core` by its own name, the other eight as `../di-effect-core/hatch_build.py`.
`di-effect-core` has no internal requirement today and names the hook all the same, so that a
requirement that a package gains later is floored without anyone remembering to configure it. The
hook finds the nearest uv workspace root above the package and refuses a package that the root's
`members` globs do not match or its `exclude` globs match. It takes the packages of the workspace
from that root's `[tool.uv.sources]` entries with `workspace = true`, leaves out the package itself,
whose extras name its own extras, and sets the specifier of each matching requirement, in the
dependencies and in every extra, to `>=` the version that the package is built with; markers and
extras stay as written, and every other requirement keeps its text. The manifests write those
requirements without a version, and the hook refuses one written with a version or a URL, so that
nothing writes the floor by hand.

A trial in a copy of the tree, with the 18 floors removed and the hook named in the nine manifests,
built the wheel of `di-effect-data` and the source distribution of `di-effect-observability` with
`>=0.4.0` on each internal requirement, built `di-effect-observability` with `>=0.5.0` once `VERSION`
read `0.5.0`, and passed `uv lock --check` with the lock unchanged.

Compared:

- `hatch-cada` 1.0.3 (MIT, published on PyPI on 2026-02-24, 411 lines): rewrites workspace
  requirements from the versions that it reads in `uv.lock` and the members' manifests, with five
  strategies for independent versions. It changes the written field the same way, so it settles no
  more than the local hook, and it adds third-party code that runs in every build. The repository has
  one version, so the package's own version is the floor, and the need is the hook's 60 or so lines.
- `hatch-dependency-coversion`: copies the package's own version into chosen requirements, which is
  this need; a vulnerability index lists only pre-releases and rates its maintenance inactive, and its
  repository was not read.
- Making `dependencies` and `optional-dependencies` dynamic, with the hook writing them in full: the
  form that the packaging specification intends for a field that a backend fills in, but every
  third-party requirement of eight packages would leave the `[project]` table, deptry and 17 test
  modules would read the built metadata instead, and uv would build each member to learn its
  requirements.
- Keeping the floors by hand with the test that compares them: the comparison that item 18 replaces
  (R4).
- Where the hook lives: ETHOS's repository paradigm refuses a script under `.config/`, which holds
  only a tool's configuration and `policy.toml`, and a Python file at the root; it admits
  `hatch_build.py` in a product directory. Nine copies would be nine sources; the hook sits with
  `di-effect-core`, on which every other package depends, and the other manifests name it by path.

Trade-off: the hook changes a field that `[project]` writes statically, which the packaging
specification says a backend cannot fill in; a tool that reads `pyproject.toml` without building
sees the internal requirements without a version. uv may be such a tool when it locks a project that
takes a package of this repository from a path or a Git source: its documentation says that it reads
the requirements of a source distribution without building when the version and the requirements
are static, which the dynamic version rules out; whether it reads those of a source tree while the
version is dynamic was not verified. Every published artifact is built, and its `Requires-Dist`
carries the floors. If a later hatchling refuses the change, the build fails and the version test
fails with it.

### 2. The floor is tested where it is made

`test_package_versions.py:85-93`, which compares the written floors with `VERSION`, leaves. The tests
of the installed metadata (`:101-113`) stay: the installed packages are built by the hook, so they
test its output. The hook gains unit tests: a requirement on a workspace package is floored in the
dependencies and in an extra, a marker and an extra are kept, the package's own extras are left alone
and a third-party requirement keeps its text; a workspace requirement written with a version or a
URL is refused, and so is a package that the workspace does not list or excludes. `:77-82` names the
hook and the root manifest among the cache keys.

### 3. The three copies read the installed version

Item 18's row does not name them, and the rule of the parent proposal sends such a consumer to the
owner before it changes; the owner decided on 2026-11-30 that they are derived. The catalog record of
`di-effect-stdlib` takes its version from the installed `di-effect-core`, which every di-effect
package shares, and writes its requirement as the manifest's `stdlib` extra writes it, without a
version; the registry test of `di-effect-observability` keeps comparing the requirement with the
extra verbatim. The registry of `di-effect-observability` gives the probe of that extra
`runtime_version_spec`, `>=` the installed version of `di-effect-observability`, the floor that the
build gives the extra, so that a `di-effect-core` upgraded alone does not make the probe refuse a
`di-effect-stdlib` that the installer accepted. The scaffold writes `di-effect-core>=` the installed
version of `di-effect-core`, and its test reads `VERSION`. `test_package_versions.py` gains a test
that the catalog record carries `VERSION`, and the registry test of `di-effect-observability` one
that the probe's floor is `VERSION`. The catalog and the registry read the metadata of their
installed package when they are imported; a package imported without its distribution metadata, a
form that the repository does not install, fails there.

Compared: keeping the three by hand for task 7.3 to raise, with the registry test loosened to compare
names and extras without the specifier; it keeps three copies and weakens a check. Cost of the
choice: the catalog reads the metadata of `di-effect-core` once, when it is imported.

## Who Relies On What Changes

- Builds: every wheel and source distribution of the nine packages.
- Tests: `test_package_versions.py`; the registry test of `di-effect-observability`; the scaffold
  test.
- Code: the optional-package catalog of `di-effect-core`, whose record of `di-effect-stdlib` only
  the registry of `di-effect-observability` reads, for the probe of its `stdlib` extra; that
  registry; and the plugin scaffold of `di-effect-cli`.
- Pages: `CONTRIBUTING.md` convention 11 and `docs/operations/release/README.md`, which say that each
  manifest requires its siblings at the version, and `packages/README.md`, which lists what a package
  holds.
- Other Changes: task 7.3 of `tooling-core-runtime-convergence`, which planned to write the floor
  `>=0.5.0` in the seventeen requirements and the three copies and now raises `VERSION` alone; the
  proposal of `ruling-and-code-repairs`, which records that group E left it.

## Files Shared With Other Changes

- `tooling-core-runtime-convergence`: its `tasks.md`, the copies, `CHANGELOG.md`.
- `data-platform-companion-services`: the manifest of `di-effect-governance`.
- `decision-record-amendments`: DR-0020, after this Change.

## Risks / Trade-offs

- A wheel built from a source distribution fails: those of eight packages lack the hook that their
  manifest names, and the wheel target of every one takes `LICENSE` and `NOTICE` from
  `../../`, which an unpacked source distribution cannot reach. Hatchling takes the version of such a
  build from `PKG-INFO`, which leaves `project.dynamic` empty, and then runs no metadata hook
  (`ProjectMetadata.core_raw_metadata` and `core`, 1.33.0); if the source distributions are ever made
  complete, a wheel built from one would carry the internal requirements without a floor, so that
  change gives the floors another way. The `PKG-INFO` of each source distribution holds the derived
  floors, built from the tree.
- The hook's file and the root manifest, whose sources the hook reads, join each package's cache
  keys; a change to either rebuilds the editable metadata of the nine packages.

## Migration Plan

Nothing is migrated. The published requirements of 0.4.0 are unchanged; the changelog says that the
build derives them.

## Open Questions

None. The owner answered the question of the three copies on 2026-11-30 (Decision 3).

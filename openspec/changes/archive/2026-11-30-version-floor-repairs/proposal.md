# Proposal: Derive The Version Floors Between Packages

## Why

This is group E of the Change `ruling-and-code-repairs`, which leaves it as a Change of its own
(decision 21). Item 18 of the re-judgment of 2026-11-28 (row DR-0020:255, unit U33) judged that
neither the record nor the code holds the ideal: the version floors between the packages are to be
derived from `VERSION` when a package is built, and no test is to compare them; the design tries the
mechanism first. Read again on 2026-11-30 at `dev` commit `61edb12f7`:

- Eight package manifests write 18 floors on other packages of the repository by hand, each
  `>=0.4.0`; the study counted 17, and group D added the floor of the `kafka` extra of
  `di-effect-data`. They are moved by hand at each release, and a test compares each with `VERSION`
  after the fact.
- Three places outside the manifests repeat a floor: the optional-package catalog of
  `di-effect-core`, the plugin scaffold of `di-effect-cli`, and the scaffold's test. Item 18's row
  does not name them.

## What Changes

- One build hook of the repository, which every package manifest names, floors each requirement on
  another package of the workspace at the version that the package is built with. The manifests
  write those requirements without a version.
- The manifests' cache keys name the hook and the root manifest, so that a change to either rebuilds
  the packages' metadata.
- The test that compares the written floors with `VERSION` leaves; the test of the installed
  metadata stays as the test of the hook, and the hook gains tests of its own.
- The three copies outside the manifests read the version of the installed `di-effect-core`, as the
  owner decided on 2026-11-30, and the probe of the `stdlib` extra of `di-effect-observability`
  checks `di-effect-stdlib` at the version of `di-effect-observability`, the floor that the build
  gives that extra (design, Decision 3).
- The pages that state the rule say that the build derives the floors.
- A test of the system clock of `di-effect-core` compares its readings within two microseconds: its
  exact order failed in about one run of five, because `datetime` drops the part below a
  microsecond, and the whole proof of this Change runs it.

Out of scope: raising the version, which `tooling-core-runtime-convergence` does with `VERSION`
0.5.0 in its task 7.3, which this Change amends so that the release commit no longer edits floors;
the wording of DR-0020, which `decision-record-amendments` amends after this Change lands.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The requirement "One Version Source Drives Every Package" of the delta of
`tooling-core-runtime-convergence` asks that each floor between the packages equal the version when
the packages are built; the hook keeps it.

## Impact

- Published metadata: unchanged in content for 0.4.0 (each internal requirement is `>=0.4.0`); from
  the next version it follows `VERSION` without an edit. A tool that reads `pyproject.toml` without
  building sees the internal requirements without a version.
- Files: the nine package manifests, the new hook, its role in `.gitattributes` and its test, the
  version test, the optional-package catalog of `di-effect-core`, the plugin scaffold of
  `di-effect-cli` and its test, the integration registry of `di-effect-observability` and its test,
  `test_clock.py`, `CONTRIBUTING.md`, `packages/README.md`, `docs/operations/release/README.md`, the
  changelog; the tasks of `tooling-core-runtime-convergence` and the proposal of
  `ruling-and-code-repairs`, each amended in a commit of its own.

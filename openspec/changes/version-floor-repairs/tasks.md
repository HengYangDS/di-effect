# Tasks

## 1. The hook

- [x] 1.1 Add the hook `packages/di-effect-core/hatch_build.py`, with the role `tooling` in
      `.gitattributes`, and its unit tests; done when the tests see a requirement on a workspace
      package floored in the dependencies and in an extra, a marker and an extra kept, the package's
      own extras left alone, a third-party requirement kept as written, a workspace requirement with
      a version refused, and a package outside the workspace members refused.
- [x] 1.2 Name the hook in the nine manifests and in their cache keys, and write the 18 internal
      requirements without a version; done when the built wheels of the eight packages that have one
      floor each internal requirement at `VERSION`, and `uv lock --check` passes with the lock
      unchanged.
- [x] 1.3 Remove the comparison of the written floors from `test_package_versions.py` and add the
      hook and the root manifest to its cache-key test; done when the module passes and its tests of
      the installed metadata see the derived floors.

## 2. The copies

- [x] 2.1 Derive the catalog record, the scaffold and the scaffold's test from the installed
      `di-effect-core`, as the owner decided, and floor the probe of the `stdlib` extra at the
      version of `di-effect-observability`; done when the registry test of
      `di-effect-observability`, the scaffold test and the catalog test pass.

## 3. Records and the whole

- [x] 3.1 Say in `CONTRIBUTING.md` convention 11 and `docs/operations/release/README.md` that the
      build derives the floors, and add the changelog entry; done when the documentation gates pass.
- [x] 3.2 Compare the readings of `test_clock.py::test_system_clock_returns_runtime_time` within two
      microseconds; done when 100,000 runs of its three readings show no violation. Its exact order
      failed in about one run of five, because `datetime` drops the part below a microsecond, and
      the whole proof of this Change runs it.
- [x] 3.3 Run the gates that run alone and the unit, property and integration suites on the lane's
      working tree; done when all pass on the tree that is committed.

## Workflow follow-up

- Amend task 7.3 of `tooling-core-runtime-convergence` so that the release commit raises `VERSION`
  and no floor, in a commit of its own.
- Record in the proposal of `ruling-and-code-repairs`, in a commit of its own after this Change's,
  that group E left it.
- The whole proof, the landing and the publication by ETHOS's flow; then the archive of this Change.

# Tasks

## 1. Refuse the removed names

- [x] 1.1 Add `di_effect_compat`, `di_effect_foundation` and the module form of the nineteen names of
      DR-0040 to the forbidden modules of the contract `no-removed-distribution`; done when the `imports`
      session passes on the lane's tree and fails on a scratch copy in which one package module imports
      `di_effect_foundation`.

## 2. Check the vendor imports

- [x] 2.1 Add the catalog record of `immutables` to the package catalog of `di-effect-core`; done when the
      catalog tests of `di-effect-core` pass.
- [x] 2.2 Add `tests/unit/repository/test_vendor_imports.py` with the three tests of the proposal, derived
      from the nine package manifests and the package catalog; done when all three pass on the lane's tree,
      and on a scratch copy each fails for its violation: an extra without a record, `networkx` imported
      with an import statement in `di-effect-stdlib`, and `kafka` or `di_effect_foundation` loaded by name
      in `di-effect-core`.

## 3. Bring the texts to the checks

- [x] 3.1 Name the test in the packaging convention of `CONTRIBUTING.md`, for the loads by a literal name
      and beside the registry tests; done when the convention says which tests check what.
- [x] 3.2 Say in the evidence of DR-0008, DR-0032 and DR-0040, with its date, what the contract refuses,
      and move each record's `record_reviewed`; done when no record says that the older removed names go
      unchecked.
- [x] 3.3 Add a dated line to decision 10 on the page `decisions.md` with the form of its checks, who
      took it, and the per-module judgement with its deferral to group D; done when the `markdown-links`,
      `prose` and `markdown-lint` gates pass.

## 4. Check the whole

- [x] 4.1 Run the thirteen gates that run alone (`config-quality`, `source-integrity`, `openspec`,
      `docs-registry`, `schemas`, `markdown-links`, `prose`, `dependency-declarations`, `import-contracts`,
      `lint`, `types`, `source-format`, `markdown-lint`) on the lane's working tree; done when all thirteen
      pass on the tree that is committed.

## Workflow follow-up

- Amend the U18 line of the proposal of `ruling-and-code-repairs` in a commit of its own, before this
  Change's commit.
- The whole proof, the landing and the publication by ETHOS's flow; then the archive of this Change.

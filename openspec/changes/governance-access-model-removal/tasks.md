# Tasks

## 1. Take the access model out of the two examples

- [x] 1.1 Rename the catalog example to `catalog_governance.py` with its package `_catalog_governance`, and
      remove its access policy, data-map view, redaction and the three access metadata keys; done when its
      catalog entry, the examples index, the governance examples README and the integration test name the
      new module and the test passes without the view.
- [x] 1.2 Remove the access check of the compliance example and its two `access.check` events, and name the
      kit's service account as the one audit actor in place of the two roles and the environment; done when
      the integration test asserts the redaction and cost events and passes.

## 2. Remove the access model from the governance package

- [x] 2.1 Delete `di_effect_governance.policy.access`, `di_effect_governance.policy.access_decision` and
      `di_effect_governance.lineage.data_map` with their tests `test_access.py` and `test_data_map_view.py`;
      done when no code or test imports them and the governance unit tests pass.

## 3. Remove the three metadata keys

- [x] 3.1 Remove `access.role`, `access.actor` and `access.env` from the policy registry and raise its
      version to 2.0.0, with the snapshot that pins the version, the metadata table and key count of the
      data-platform appendix and the key count of the data-platform overview; done when no code, test or
      guide names the keys, both counts read 168, the appendix names version 2.0.0, and the registry, envelope
      and export-contract tests pass.

## 4. Bring the records and guides to the code

- [x] 4.1 Describe the governance package as it is in `governance-observability.md` and the package README:
      redaction and the audit builder, the examples table with the renamed catalog example; done when
      neither names a removed module and the `markdown-links` and `docs-registry` gates pass.
- [x] 4.2 Amend DR-0051: its Consequences on the catalog example, its evidence keeping the three module paths
      as text with their removal by this Change, and a line in its change table; done when the record links
      to no missing file and the `markdown-links`, `docs-registry` and `prose` gates pass.
- [x] 4.3 In the changelog's unreleased section, list the three modules under "Breaking: module paths", the
      three keys and the registry's version under a Breaking sub-heading of Removed, the example's rename
      under "Repository content", and update the `di-effect-governance` and `di-effect-data` lines of the
      package impact summary; done when each name appears with what replaces it or that nothing does.

## 5. Check the whole

- [x] 5.1 Run the thirteen gates that run alone (`config-quality`, `source-integrity`, `openspec`,
      `docs-registry`, `schemas`, `markdown-links`, `prose`, `dependency-declarations`, `import-contracts`,
      `lint`, `types`, `source-format`, `markdown-lint`) on the lane's working tree; done when all thirteen
      pass on the tree that is committed.

## Workflow follow-up

- The whole proof, the landing and the publication by ETHOS's flow; then the archive of this Change.

# Tasks

## 1. The tests that falsify each scenario

- [x] 1.1 Write `tests/unit/repository/test_layer_direction.py` with a helper that reads the three
      contract ids from `.config/checks/import-linter/import-linter.toml` and a helper that returns
      the cross-package imports of `packages/*/src`; assert both helpers on the real tree.
- [x] 1.2 Red then green: `test_the_declared_product_layers_follow_the_architecture` fails when a
      layer is removed from `product-layers`, and passes on the tree as it stands.
- [x] 1.3 `test_an_undeclared_package_import_fails` writes a package pair into a temporary directory,
      scans it, and asserts the report names the importer and the imported package.
- [x] 1.4 `test_an_import_of_a_retired_distribution_fails` does the same for one of the 26 names in
      `no-removed-distribution`, and asserts that no module in the real tree imports one.
- [x] 1.5 `test_the_core_layers_are_the_five_of_dr_0002` asserts the `core-layers` declaration names
      exactly the five semantic layers, and that no other file in the repository declares them again.
- [x] 1.6 `test_a_forwarding_wrapper_is_reported` asserts the scan of D3 finds exactly the four
      allowlisted shapes, and that a fixture wrapper added to a scratch module is reported.
- [x] 1.7 `test_a_wrapper_chain_resolves_to_one_authority` asserts each allowlisted entry names its
      final target, and that a chain whose last step is not an allowlisted name is reported.
- [x] 1.8 Bind `governed package metadata declares direct dependencies` to the existing
      `test_every_module_loaded_by_name_belongs_to_a_declared_distribution` rather than extend it: a
      scan of every statically imported third-party root found one, `httpx` in `di-effect-governance`,
      which is imported only under `TYPE_CHECKING` and loaded by name from the `openmetadata` extra
      that declares it. A second scan would repeat that test's subject.

## 2. The declaration and the binding

- [x] 2.1 Add the `[tool.layer_direction.forwarding]` allowlist to the contract file, one row per
      shape with its reason, and the test that refuses an entry without one.
- [x] 2.2 Add `- Acceptance:` to all seven scenarios in the capability delta.
- [x] 2.3 Add `layer-direction` to `BOUND` in `tests/unit/repository/test_spec_acceptance.py`.

## 3. Verification

- [x] 3.1 Confirmed by mutation: removing one package from the declared layers fails
      `test_the_declared_packages_import_downward_only` with the package named. The two tests that say
      the check MUST fail assert on a fixture that is broken by construction.
- [x] 3.2 `nox -s imports deps`: both successful; the `tests` session runs in the proof.
- [x] 3.3 `openspec validate layer-direction-acceptance --strict`: valid.

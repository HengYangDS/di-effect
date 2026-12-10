# Tasks

## 1. The tests that falsify each scenario

- [x] 1.1 Write `tests/unit/repository/test_layer_direction.py` with a helper that reads the three
      contract ids from `.config/checks/import-linter/import-linter.toml` and a helper that returns
      the cross-package imports of `packages/*/src`; assert both helpers on the real tree.
- [x] 1.2 `test_the_declared_packages_import_downward_only` fails when a package is removed from
      `product-layers` or an import crosses a layer, and passes on the tree as it stands.
- [x] 1.3 `test_an_undeclared_package_import_fails` writes a package pair into a temporary directory,
      scans it, and asserts the report names the importer and the imported package.
- [x] 1.4 `test_an_import_of_a_retired_distribution_fails` does the same for one of the 26 names in
      `no-removed-distribution`, and asserts that no module in the real tree imports one.
- [x] 1.5 `test_the_core_layers_are_the_five_of_dr_0002` asserts the `core-layers` declaration names
      exactly the five semantic layers of DR-0002, and that the record still states Layers 0-4. The
      clause that no other surface restates them is not machine-checked; design D4 says why.
- [x] 1.6 `test_a_forwarding_wrapper_is_reported` asserts the scan of D3 over the packages, the
      examples and the tools finds exactly the eight shared shapes the contract allows, by path and
      by authority.
- [x] 1.7 `test_a_wrapper_chain_resolves_to_one_authority` builds a two-step chain in a temporary
      module and asserts both wrappers resolve to the one authority they end at, and that every
      allowlisted entry names an authority the tree defines.
- [x] 1.8 `test_every_static_third_party_root_is_declared` reads each package's statically imported
      third-party roots and asserts a declared distribution provides each. The name-loading test in
      `test_vendor_imports.py` cannot see a static import, which is what the scenario is about.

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

## 4. The review's findings

An independent review read the whole Change before the archive: eleven findings, five blocking. Each
is answered here, in code or in this record.

- 1 (blocking) The dependency scenario was bound to a test that cannot see a static import, and the
  design said a scan was extended that was not. Answered: `test_every_static_third_party_root_is_declared`
  is added and bound; D5 and task 1.8 say so.
- 2 (blocking) The forwarding test compared dictionary keys, so every allowlisted target was
  unchecked. Answered: the test now compares the whole mapping, path and authority.
- 3 (blocking) The scan covered only package sources, where the scenario names scripts and examples
  too, and it reported private helpers. Answered: it scans `examples/` and `tools/` as well, and it
  reports only a wrapper another module imports, which is what "shared" means in the scenario; D3
  and D4 state the boundary.
- 4 (blocking) Four tasks and one proposal sentence claimed assertions the code did not make.
  Answered: each is corrected above, and the clause that stays unbound is named.
- 5 (blocking) The reason given for `run_builtin_checks` claimed callers it does not have. Answered:
  the scan now reports only shared wrappers, and that entry is gone with it.
- 6 (advisory) The reader diverged from the contract on the `TYPE_CHECKING` else branch and on the
  contract's own fields. Answered: the guarded nodes are skipped and the `else` branch is read;
  forbidden names match by their whole dotted prefix.
- 7 (advisory) The clause that no other surface restates the five layers is untested. Recorded as
  unbound in D4 with the reason.
- 8 (advisory) README examples were not scanned for removed namespaces. Answered: the test reads the
  import lines of every tracked README.
- 9 (advisory) The Change's documents were not Prettier-formatted. Answered: the repository's
  Prettier config was applied to the four files.
- 10 (advisory) The proposal counted 28 tests where the capability has 28 scenarios. Answered: the
  proposal names 28 scenarios and 41 references.
- 11 (advisory) D1 said a restated layer list would be a second source, while the test restates the
  five core layers. Answered: D1 now separates the product edges, read from the contract, from the
  core model, asserted against the specification.

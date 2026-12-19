# Tasks

## 1. Shared test helpers

- [x] 1.1 Add `is_declaration_only_module` and `registry_probe_sources` to `tests/_factories.py`.
      Done when a package root with only a docstring returns true, a root with code returns false,
      and a probe call with a literal package name raises while a registry constant returns its
      registry module.

## 2. CLI surface

- [x] 2.1 Replace the removed-option tests in `test_doctor_app.py` and `test_doctor_init_command.py`
      with a closed option-set check for `doctor plan`, `doctor graph`, `doctor plugins` and
      `init`, and a generic unknown-option and unknown-command usage-error check. Done when the
      option sets equal the declared lists and an input outside them exits 2 with empty stdout.
- [x] 2.2 Drop the `--config` absence from the root-help test in `test_doctor_app.py`. Done when
      the test asserts the listed commands and global option only.

## 3. Module public surfaces

- [x] 3.1 Rewrite the absent-attribute tests in `test_async_bridge.py`, `test_map_backend.py`,
      `test_system_config.py`, `test_config_extra.py`, `test_di_facade.py` and the resources CLI
      `test_registry.py` as public own-surface equalities. Done when each test fails when an
      extra public name is bound in its module.
- [x] 3.2 Rewrite the `__all__` absence checks in `test_casting_parse.py`, both
      `test_coverage_reload.py` files, `test_typeguards_constants.py` and
      `test_constants_map_backend.py` as declaration-only package-root checks or a parse-helper
      surface equality. Done when each test fails when a package root gains a statement.
- [x] 3.3 Replace the two retired-attribute checks in `test_compiled_source_models.py` with an
      equality on the model's `attrs` field names. Done when the field tuple equals
      `("plan", "_task_callables")`.

## 4. Workspace package allowlist and projection package

- [x] 4.1 Replace the forbidden-namespace scan and its synthetic test in `test_layer_direction.py`
      with the workspace package root allowlist and a synthetic out-of-allowlist import. Done
      when the scan passes on the tree and reports `di_effect_unknown` for the synthetic module.
- [x] 4.2 Replace the removed-distribution manifest check in `test_package_isolation.py` with the
      workspace distribution allowlist. Done when every declared internal distribution is one of
      the workspace distributions.
- [x] 4.3 Rewrite the projection namespace test in `test_mapping.py` as a closed package file set,
      a declaration-only root and an import allowlist of `mapping`. Done when an import from the
      package root fails the check.

## 5. Optional dependency probes and registry facts

- [x] 5.1 Rewrite the eight `does_not_redeclare` tests to assert the registry modules their probe
      calls draw from, using `registry_probe_sources`. Done when each test passes and a module
      probing a literal package name fails.
- [x] 5.2 Rewrite the catalog and probe-model tests in `test_optional_dependency_catalog.py` as a
      closed optional package file set, a closed catalog public surface, and an allowlist of
      descriptor constructors and probe record types used by package registries and dependency
      modules. Done when each check fails when a disallowed constructor or class appears.
- [x] 5.3 In the data quality `test_integration_registry.py`, replace the `soda` membership check
      with the equality on `integration_ids()` and keep the refusal assertions. Done when the
      refusal tests pass and the id tuple equals `("dbt", "great_expectations")`.

## 6. Specification deltas and verification

- [x] 6.1 Write the MODIFIED deltas for `layer-direction` and `package-isolation` with the new
      acceptance test names. Done when `openspec validate positive-test-constraints --strict`
      passes.
- [x] 6.2 Run the changed unit tests and the repository check sessions. Done when every changed
      test passes and the check sessions are green.
- [x] 6.3 Mutation-check each new equality and allowlist by changing one accepted item in a copy
      and seeing the test fail. Done when every new check has a recorded failing mutation.

## 7. Remaining lines from the repository-wide positive-contract scan

- [x] 7.1 Rewrite the thirteen scan lines in the nine untouched test files as equalities over the
      complete current set: lock wheels, OpenLineage requirement, IR envelope keys, provider
      payload keys, compiled callable, Mermaid node lines and scope distribution, refused-mutation
      tree listings, pack manifest keys, published archive partitions and the DolphinScheduler raw
      script. Done when the eight unit files pass and each new equality fails on one changed
      accepted item.

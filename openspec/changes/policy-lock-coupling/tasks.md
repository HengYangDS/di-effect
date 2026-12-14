# Tasks

## 1. The tests

- [x] 1.1 Add `test_every_recorded_package_is_one_the_lock_carries` to
      `tests/unit/repository/test_audit_policy.py`: read the policy and `uv.lock`, and assert that
      each record's `package`, normalised by `noxfile._distribution`, is one of the lock's registry
      packages. Done when it passes on the current policy and fails for a workspace package.
- [x] 1.2 Tighten the row checks of `test_repository_policy_rows_are_complete_and_dated`: a text
      field is a non-empty string, and `source` is a list of strings holding the id. Done when a
      policy with `source = "PYSEC-2021-876"` and one with `package = 5` each fail that test.
- [x] 1.3 Mutate the policy to name a package the lock does not carry, run the file's tests, and read
      the failure. Done when the failure names that package, and the policy is byte-identical to its
      committed content afterwards.
- [x] 1.4 Run `tests/unit/repository/test_audit_policy.py` under the repository's pytest
      configuration. Done when every test in the file passes.

## 2. Verification

- [x] 2.1 Run `openspec validate policy-lock-coupling --strict` and `ruff format --check` on the test
      file. Done when neither reports a finding.
- [x] 2.2 Check this Change's Markdown with the repository's own formatter, configured by
      `.config/checks/prettier/prettier.toml` and `.config/checks/prettier/prettierignore`.
      `ethos lane format` refuses these paths as another formatter's, so it is not that check. Done
      when the formatter reports no file.

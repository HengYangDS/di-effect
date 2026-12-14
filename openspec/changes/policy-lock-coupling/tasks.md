# Tasks

## 1. The tests

- [x] 1.1 Add `test_every_recorded_package_is_one_the_lock_carries` to
      `tests/unit/repository/test_audit_policy.py`: read the policy and `uv.lock`, and assert that
      each record's `package`, normalised by `noxfile._distribution`, is one of the lock's names.
      Done when it passes on the current policy.
- [x] 1.2 Tighten the row checks of `test_repository_policy_rows_are_complete_and_dated`: a text
      field is a non-empty string, `source` is a list of strings holding the id, and the policy holds
      at least one record. Done when each of these policies fails that test: one with
      `source = "PYSEC-2021-876"`, one with `package = 5`, and one with no record at all.
- [x] 1.3 Mutate the policy to name a package the lock does not carry, run the file's tests, and read
      the failure. Done when the failure names that package, and the policy is byte-identical to its
      committed content afterwards.
- [x] 1.4 Run `uv run --frozen python -m pytest -c .config/checks/pytest/pytest.toml --rootdir=.
      tests/unit/repository/test_audit_policy.py`. Done when every test in the file passes.

## 2. Verification

- [x] 2.1 Run `openspec validate policy-lock-coupling --strict` and
      `uv run --frozen python -m ruff format --check tests/unit/repository/test_audit_policy.py`.
      Done when neither reports a finding.

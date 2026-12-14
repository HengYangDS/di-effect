# Tasks

## 1. The policy

- [x] 1.1 Remove the four `[[unpatched]]` records for `orjson` and the comment that introduces them
      from `.config/checks/pip-audit/policy.toml`, leaving the `apache-dolphinscheduler` exception.
      Done when the file names no `orjson` and `recorded_ids` returns only `PYSEC-2021-876`.
- [x] 1.2 Run `uv run --frozen python -m nox -s audit`. Done when it reports no known vulnerability
      and warns of one applied record.
- [x] 1.3 Let `test_repository_policy_rows_are_complete_and_dated` read a table that holds no row,
      keeping every field, source and date check on the rows it reads and refusing a table the policy
      does not declare. Done when the test passes on this policy, fails on a row missing `scope`,
      and fails on a row whose review date does not follow its recorded date.

## 2. Verification

- [x] 2.1 Run `uv run --frozen python -m pytest tests/unit/repository/test_audit_policy.py` and
      `openspec validate supply-audit-records --strict`. Done when neither reports a failure.

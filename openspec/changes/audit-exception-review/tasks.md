# Tasks

## 1. The record

- [x] 1.1 Move `review` in the one `[[exception]]` row of `.config/checks/pip-audit/policy.toml` from
      2026-12-15 to 2027-01-15, leaving every other field as it is. Done when the row's only
      difference from its previous content is that line.
- [x] 1.2 Prove the new date bounds the record: call `noxfile.judge_exceptions` on the policy's row
      with a finding that carries `PYSEC-2021-876` on `apache-dolphinscheduler`, once at 2027-01-14 and
      once at 2027-01-16. Done when the first returns no review-date failure and the second returns
      the failure naming 2027-01-15.
- [x] 1.3 Run `uv run --frozen python -m nox -s audit`. Done when it reports no known vulnerability
      and one applied record.

## 2. Verification

- [x] 2.1 Run `uv run --frozen python -m pytest -c .config/checks/pytest/pytest.toml --rootdir=.
    tests/unit/repository/test_audit_policy.py`, `ethos lane format --check
    .config/checks/pip-audit/policy.toml` and `openspec validate audit-exception-review --strict`.
      Done when none of the three reports a failure.

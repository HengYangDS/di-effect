# Tasks

## 1. The file

- [x] 1.1 Run `taplo fmt` on `.config/checks/pip-audit/policy.toml` with the repository's settings
      and verify the diff against the committed file is the trailing blank line alone. Done when
      `taplo fmt --check` reports the file unchanged.
- [x] 1.2 Run `uv run --frozen python -m nox -s audit`. Done when it reports no known vulnerability
      and warns of one applied record.

## 2. Verification

- [x] 2.1 Run `uv run --frozen python -m pytest tests/unit/repository/test_audit_policy.py` and
      `openspec validate audit-policy-format --strict`. Done when neither reports a failure.

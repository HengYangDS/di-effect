# Proposal: Couple the Audit Policy to the Packages the Lock Carries

## Why

`.config/checks/pip-audit/policy.toml` records advisories against packages by name, and nothing
checks that name against `uv.lock`, so a record outlives its package silently. The supply refresh
relocked `prefect` from 3.9.7 to 3.9.8, `orjson` left the lock with it, and four `orjson` records
stayed in the policy. The `audit` session refused them — "unpatched PYSEC-2026-4403 on orjson matches
no finding: remove it" — the full proof's `dependency-audit` gate blocked on that failure, and
`behavior` and `ducklake-acceptance` blocked behind it. Repairing it needed a second Change and
another proof cycle.

The `audit` session does catch this. What it costs is the whole session: a request to the advisory
index, an install of the check group, and a failure that arrives after `mise run check` has already
passed. The same fact is readable in the checkout, from two files, with no network.

An independent review of the archived Change that dropped those records found the file's row checks
narrower than they read: a `source` written as one string passes the check that its id appears in it,
a numeric `package` passes, and a policy holding no record at all passes. The gaps are in the same
file and are answered here.

## What Changes

- `tests/unit/repository/test_audit_policy.py` gains one test: every record in the policy names a
  package `uv.lock` carries, compared through the normalisation the audit session already uses.
- Its row checks gain the clauses the review found missing: a text field must be a non-empty string,
  `source` a list of strings that holds the id, and a policy that records no advisory at all fails
  instead of passing with nothing to read.
- Nothing else changes: no record, no judge, no session.

Out of scope: whether a recorded advisory is real or still unpatched, which needs the advisory index,
and any check on a locked version.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The requirement that a record apply to a finding on the locked package is what the judges
already enforce; this test states the same premise where a test can read it, and no requirement's
text changes.

## Impact

- `tests/unit/repository/test_audit_policy.py`, one test.
- `tests-3.14` gains one assertion over the policy and the lock.
- No product code, dependency, lock or policy change.

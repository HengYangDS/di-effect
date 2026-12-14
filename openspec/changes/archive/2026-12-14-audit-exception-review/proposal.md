# Proposal: Renew the Audit Exception's Review Date

## Why

The policy holds one exception, `PYSEC-2021-876` on `apache-dolphinscheduler`, recorded on 2026-11-15
with a review date of 2026-12-15. `noxfile.judge_exceptions` fails an exception whose review date has
passed, so from 2026-12-16 the `audit` session fails, the full proof's `dependency-audit` gate blocks
on it, and `behavior` and `ducklake-acceptance` block behind that gate. Every other check stays green
in the meantime, so the failure arrives as a proof that cannot start rather than as a finding.

The owner decided on 2026-12-14 to renew the review for one period, after the advisory was read again
and found unchanged.

## What Changes

- `review` in the one `[[exception]]` row moves from 2026-12-15 to 2027-01-15.
- Nothing else changes: not `id`, `package`, `reason`, `recorded` or `source`, and not the policy's
  header, the judges or the session.

Out of scope: re-judging whether the exception should exist at all, and any second record.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The requirement that an exception apply while its package carries the advisory, and fail past
its review date, is unchanged; only the date in one record moves.

## Impact

- `.config/checks/pip-audit/policy.toml`, one value.
- `audit` keeps reporting one applied record, and `dependency-audit` keeps passing.
- No product code, dependency, lock or test change.

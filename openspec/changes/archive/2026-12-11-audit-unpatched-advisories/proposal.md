# Proposal: Record Unpatched Advisories Without Claiming They Do Not Apply

## Why

The full proof's `dependency-audit` gate ran the `audit` session on 2026-12-11 and found four
advisories on `orjson 3.13.0`: `PYSEC-2026-4403`, `-4404`, `-4405` and `-4406`, published 2026-12-08
and 2026-12-10. The four name no fixed release: OSV records `last_affected` at `3.13.0`, which is
the newest release on PyPI, and the advisory batch is titled unpatched. The package arrives only
through `prefect`, which `di-effect-orchestration[prefect]` declares as an extra.

The repository's audit policy admitted no way to pass such a finding. Its one table, `[[exception]]`,
is for an advisory the locked package is not affected by, and its header said a real vulnerability
is repaired in the lock and never excepted. None of the four can be repaired in the lock, and the
locked release is affected by all four. So every Change is blocked on advisories none of them
introduced.

## What Changes

- `dependency-audit` gains a second, narrower kind of recorded finding: an advisory with no fixed
  release, recorded with its exposure, its replacement condition and a review date.
- The policy states the rule for both kinds: a finding that a release fixes is repaired in the lock
  and never recorded. A finding with no fixed release that affects the locked package is recorded
  with how the repository reaches it, and the record is re-read at its review date.
- The four `orjson` advisories are recorded, reached through the `prefect` extra, with a review date
  of 2026-12-18. The record does not claim the repository is safe from them: the extra is in the
  lock and the examples build a Prefect flow.

Out of scope: removing `prefect`, changing the lock, and any other finding.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repository-checks`: states what the proof's dependency audit must do with a finding that has no
  fixed release, and what its record must carry.

## Impact

- `.config/checks/pip-audit/policy.toml` and `noxfile.py`'s `audit` session and exception judge.
- `tests/unit/repository/test_audit_policy.py`.
- No product code and no dependency change.

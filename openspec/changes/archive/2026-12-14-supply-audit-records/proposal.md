# Proposal: Drop the Audit Records for a Package the Lock No Longer Carries

## Why

The supply refresh relocked `prefect` from 3.9.7 to 3.9.8, which no longer depends on `orjson`, so
`orjson` left `uv.lock`. The audit policy still records four unpatched advisories on
`orjson 3.13.0` — `PYSEC-2026-4403` to `-4406`, recorded on 2026-12-11 — and the `audit` session
fails on a record that matches no finding: `unpatched PYSEC-2026-4403 on orjson matches no finding:
remove it`. The full proof's `dependency-audit` gate blocks on it, and `behavior` and
`ducklake-acceptance` block behind `dependency-audit`.

The records were right when they were written: the lock carried `orjson 3.13.0` through the
`prefect` extra, and all four advisories affect it with no fixed release. Nothing about the
advisories changed. The repository stopped reaching the package.

## What Changes

- The four `[[unpatched]]` records for `orjson`, and the comment that introduces them, leave
  `.config/checks/pip-audit/policy.toml`. The `apache-dolphinscheduler` exception stays.
- Nothing else changes: not the policy's header, the `audit` session, its judges or its lock.

Out of scope: removing the `prefect` extra, changing the lock, and any other finding.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The `repository-checks` requirement that a record match a finding on the locked package is
what refuses these records; no requirement names a package, and removing a stale record is the
response that requirement asks for.

## Impact

- `.config/checks/pip-audit/policy.toml`.
- The audit session's `--ignore-vuln` list loses four ids that hid nothing, so its report counts the
  one recorded exception again.
- No product code, no dependency and no lock change.

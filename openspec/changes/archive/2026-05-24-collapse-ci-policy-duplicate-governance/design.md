# Design: Collapse CI Policy Duplicate Governance Gates

---

## Decision

Hosted CI policy jobs must run governance checks through `di-effect policy run` profiles only. The
templates must not append a second shell-maintained list of Python/public-private governance
commands after the profile completes.

This keeps three concerns separate:

- CI decides event context, cache restoration, and artifact publication.
- Policy profiles decide which checks run and at what scope.
- Individual checks own their implementation details.

---

## Rationale

The removed blocks repeated checks already selected by `fast-cached` and `full-cached`, including
governed Python coverage, Python blank-line layout, module layout, public API registry,
private-symbol access, public/private alias boundary, execution-surface private access, and
exception-budget validation.

Keeping those commands in CI violates SSOT: a profile update could change scope or membership while
the CI shell list remains stale. It also violates DRY by running checks twice in the same job.

---

## Validation Strategy

Template-level tests prove both sides of the contract:

- hosted CI still invokes the cached fast policy profile;
- hosted CI no longer includes the removed duplicate governance shell gates.

OpenSpec validation preserves the capability-level rule that profile selection, not CI-local shell
lists, owns hosted policy governance membership.

# Design: Fix Hosted CI Bootstrap Path

---

## Decision

Use `var/tools/ci/bin` as the GitLab CI helper-binary and command-plane bootstrap root.

---

## Rationale

`var/tmp` is intentionally disposable. Policy and cleanup gates may prune empty temp parents or
other disposable state, and hosted GitLab jobs execute multiple script blocks in one shell context
where command lookup can retain a resolved PATH entry. A command-plane shim under `var/tmp/ci/bin`
therefore couples subsequent job steps to temp-state lifetime.

`var/tools` is the repository's registered live tool runtime state root. Registering the `ci`
subject makes the path explicit to layout governance and keeps the command bootstrap under the same
artifact policy that protects other live runtime subjects.

---

## Rejected Alternatives

- Keep the shim under `var/tmp` and recreate it before each script block. This preserves the fragile
  temp-state coupling and requires every future CI script block to remember the rebinding.
- Replace every hosted GitLab `di-effect` invocation with `./di-effect`. This bypasses one symptom
  but leaves downloaded helper binaries and local emulator bootstrap paths split from the hosted
  contract.
- Disable or relax var layout governance for CI. That would hide unregistered runtime subjects
  instead of making the new stable subject explicit.

---

## Validation Strategy

Validation uses three layers:

- Text-level regression tests assert every GitLab CI surface uses the stable CI tool bin and does
  not reintroduce `var/tmp/ci/bin`.
- Artifact policy tests assert `var/tools/ci` is a registered live runtime subject.
- GitLab local emulator runs prove the local command-plane bootstrap observes the same stable path
  before remote publication.

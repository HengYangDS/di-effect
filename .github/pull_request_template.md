# Pull Request Checklist

---

## Summary

- [ ] Scope and intent are described explicitly.
- [ ] Spec delta is documented in [OpenSpec changes](../openspec/changes/README.md) or
  [OpenSpec specs](../openspec/specs/README.md) when required.

---

## Execution Boundary Checklist

- [ ] Local quality/test/CI gates were run in Docker gate (`gate-dev`/`gate-ci`), not host Python.
- [ ] `di-effect repo check boundaries execution` passes.
- [ ] [`.githooks/pre-commit`](../.githooks/pre-commit) and
  [`.githooks/pre-push`](../.githooks/pre-push) behavior was preserved or intentionally updated.
- [ ] Break-glass (`DI_EFFECT_ALLOW_HOST_GATES=1`) was not used, or usage is justified below.

---

## Concurrency and Ownership Checklist

- [ ] Manual human window lock (`var/tools/autonomous/locks/manual-window.lock`) handling is
  respected.
- [ ] Agent/unattended git policy remains aligned with
  [`.config/tooling/control_plane/git.unattended.toml`][ref-1].
- [ ] Unexpected in-scope workspace changes were intentionally included and validated.

---

## Validation

- [ ] Unit tests updated and passing for touched modules.
- [ ] Relevant hook or CI-smoke path validated.
- [ ] Section header governance check passed (`di-effect repo check governance sections --check`),
  and any temporary exception is registered with owner/reason/expiry.

---

## Notes (optional)

- Evidence / run logs:
- Break-glass rationale:

[ref-1]: ../.config/tooling/control_plane/git.unattended.toml

# Design: Pre-Push Profile Repair Help Contract

---

## Decision

Use the existing help-contract writer. The command-plane inventory remains authoritative; the lock
is refreshed as its tracked public help projection.

## Rationale

The full policy failure was projection drift, not a missing command implementation. Updating the
lock through the checker preserves one source of truth and lets pre-push prove the profile-repair
command's public help surface without hand-editing generated JSON.

## Validation

- Run `di-effect repo check cli help-contract --write`.
- Run `di-effect repo check cli help-contract`.
- Run OpenSpec validation, skill checks, and fast-cached policy before archive and commit.

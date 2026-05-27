# Design: Strict Audit Commit Frontload

---

## Context

`strict_quality` already defines the SSOT for strict prose scope and Vale config in
`.config/tooling/repo/lint_gates.toml`. The failure was not rule quality; it was placement. The
default commit lane skipped heavy prose hooks, and the existing prose hook covered `docs` and
`rules` only. OpenSpec archived prose therefore reached pre-push before strict Vale saw it.

---

## Decisions

- Reuse `repo check quality strict-audits` instead of creating a separate OpenSpec prose command.
- Add explicit file arguments to `strict-audits` only for `--mode vale`.
- Disable strict-audit cache automatically when explicit files are supplied; file-scoped pre-commit
  checks are already small and must not reuse a full-repo cache entry.
- Filter supplied files through the configured strict Vale scope before invoking Vale.
- Add the same `strict-vale-changed` hook to fast and full pre-commit configs so the default path
  and full path share semantics.

---

## Rejected Alternatives

- **Run full strict audits on every commit.** This catches the defect, but it shifts full-push cost
  into the normal edit loop.
- **Add a Vale-specific bespoke hook.** This duplicates command ownership and bypasses the strict
  audit SSOT.
- **Add an allowlist for archived OpenSpec prose.** The user explicitly prohibited exemptions, and
  exemptions would preserve the gate placement defect.

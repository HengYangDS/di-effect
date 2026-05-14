# Design: Harden Decision Update Authoring Safety

---

## Context

ADR and DEC semantic updates mutate primary records. The command already validates target version,
dates, change class, authority delta, and evidence. It still lacks optimistic-authoring safety:
callers do not declare the current version they reviewed, and there is no command-level no-write
preview.

---

## Goals / Non-Goals

**Goals:**

- Make every semantic update declare the current version it advances from.
- Prevent stale writers from advancing a record after another update landed.
- Provide dry-run validation that reports the exact record path and version transition without
  writing or refreshing derived artifacts.
- Prevent placeholder or generic evidence from entering the decision ledger.

**Non-Goals:**

- Do not infer decision prose changes.
- Do not create a second changelog outside `Decision Change Ledger`.
- Do not change ADR/DEC status or supersession semantics in this change.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official new change <slug>`
  - `di-effect repo openspec official validate --changes`
  - `di-effect repo openspec official archive <slug> --yes`

- Repo-local extensions retained:

  - `di-effect docs decision update`
  - ADR/DEC metadata, integrity, generated artifact, and command-plane checks

- Rejected parallel workflow:

  - Relying on git single-writer checks alone. Those checks protect worktrees; they do not prove the
    caller reviewed the same semantic decision version that is about to be advanced.

---

## Decisions

- `--from-version` is required. It must use the same `major.minor` shape as `--version` and match
  the current body metadata `Decision Version`.
- `--dry-run` performs full validation and renders a success detail, but it does not write the
  primary record and does not refresh generated decision artifacts.
- Placeholder evidence and authority text fail before mutation. The command remains conservative: it
  rejects known weak tokens rather than trying to judge the full quality of prose.
- The existing version-increase and ledger-preservation invariants remain unchanged.

---

## Risks / Trade-offs

- Existing scripts that omit `--from-version` will fail. This is intended because decision updates
  are authority events, not best-effort metadata edits.
- Placeholder filtering cannot prove evidence quality. It only blocks obvious non-evidence; the
  operating model and review gates still carry the semantic-quality burden.

---

## Migration Plan

- Add `--from-version` and `--dry-run` to the command binding.
- Extend runtime validation and no-write behavior.
- Update tests, command-plane examples, and decision operating guidance.
- Archive the OpenSpec change after validation.

---

## Open Questions

- None.

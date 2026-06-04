# Design: status-completion-claims

---

## Decision

Status task payloads reuse `completion_claims_from_closeout_plan` instead of reconstructing
completion semantics inside the status command.

---

## Rationale

The status command is an output surface, not a semantic owner. Completion-claim judgment belongs in
a read-model helper that projects existing closeout-plan evidence. Reusing that helper keeps
`di-effect control-plane status --json` aligned with task convergence profiles and avoids two local
definitions of `local_task_complete` or `publication_complete`.

Publication completion remains false because the status command has no explicit publication or
freshness proof input. Reporting `publication_proof` as the gap is more accurate than inferring
publication from local closeout readiness.

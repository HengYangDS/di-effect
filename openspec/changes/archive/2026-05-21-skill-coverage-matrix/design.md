# Design: Skill Coverage Matrix

---

## Decisions

### Activation Contracts Stay The Authority

The matrix is a read-only projection of `.config/tooling/repo/skill_activation_contracts.toml`. It
does not own path matching, subject ownership, lifecycle state, or composition rules. Those remain
inside the existing activation-contract model and validation gates.

### One Projection, Two Views

The JSON payload exposes one `coverage_matrix` object with:

- `summary`: compact portfolio counts.
- `skills`: per-skill subject, authority, operation, path, proof, interface, and reference posture.
- `required_scope`: required root/path rows with matched skills and covered state.

The Markdown report renders the same object into `Coverage Matrix` and `Required Scope` sections.
There is no separate Markdown-only computation.

### Proofs And References Are Posture Signals

Proof-suite presence and reference counts help reviewers see whether an owner has behavioral proof
and deeper guidance. They do not affect routing coverage and do not create a second MECE axis.

### Keep The CLI Thin

Matrix construction and rendering live in `skill_coverage_matrix.py`. The `skill-scan` command only
attaches the projection to the report and delegates Markdown rendering.

---

## Alternatives Considered

- Add a hand-maintained coverage table. Rejected because it would duplicate the activation contract.
- Fold coverage rows into ordinary opportunities. Rejected because a complete matrix is status
  posture, while opportunity rows should stay issue-oriented.
- Derive required scope from filesystem roots. Rejected because the activation contract already owns
  the governed required-root and required-path list.

---

## Validation

- Unit tests cover JSON matrix projection and Markdown rendering.
- `skill-scan --check`, `skill-proof --check --fail-on-findings`, and activation-contract checks
  verify integration with the existing skill portfolio gates.
- OpenSpec validation and change-completeness checks verify lifecycle evidence.

# Design: Pre-Push Strict Archive Format Cleanup

---

## Decision

Use existing canonical generators only:

- `di-effect docs format markdown <strict-audit paths>`
- `di-effect repo quality-inventory generate`

The archive edits are formatter-owned line wrapping and list-shape normalization. The quality
inventory edit is generated from the current command and proof surface graph.

## Rationale

The full strict audit scanned the composed publication range, not only the newest task slice. That
is why it found archived OpenSpec files created by earlier local commits. Formatting those files in
one batch removes the strict-audit residue without changing archive semantics.

The quality inventory reprobe already identified the correct generated projection change. Running
the generator in the task worktree keeps primary clean and makes the projection part of the closeout
commit.

## Validation

- Run docs fast over the formatted archived OpenSpec files and change documents.
- Run quality inventory generation/check.
- Run OpenSpec validation and spec-delta checks.
- Run skill activation, skill scan/proof, and fast-cached policy.
- Archive the change and rerun post-archive gates before commit.

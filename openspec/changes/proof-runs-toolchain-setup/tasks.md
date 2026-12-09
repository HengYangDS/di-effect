# Tasks

## 1. Proof

- [x] 1.1 Add the gate `toolchain-setup` to `.ethos/profile.toml`: `kind = "lint"`, the command
      `mise run --dry-run bootstrap`, judged by its exit code. Verify: the full proof runs it and it
      passes.
- [x] 1.2 Confirm the command fails when the declared task does not render. Verify: with the
      parent's `bootstrap` template in a scratch copy of the toolchain, the command exits nonzero.
- [x] 1.3 Name `toolchain-setup` in `proof.code_correctness_gates`, and add
      `tests/unit/repository/test_proof_gates.py`, which asserts that the declared gates and that
      list name the same set. Verify: the test passes, and the full proof's gate list names
      `toolchain-setup`.

## 2. Gates

- [x] 2.1 Run the repository's full proof through ETHOS on the final commit and verify every gate
      passes.
- [x] 2.2 Run the official `openspec validate proof-runs-toolchain-setup --strict` and verify it
      passes.

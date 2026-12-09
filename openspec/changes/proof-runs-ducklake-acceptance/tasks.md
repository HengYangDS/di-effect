# Tasks

## 1. The acceptance session

- [x] 1.1 Add the root dependency group `ducklake` naming `di-effect-data[duckdb,pyarrow]`, and
      the `ducklake` nox session that creates a SQLite catalog and a data directory under its
      report root, names both in the two environment variables, and runs the modules its tuple
      names. Verify: `uv run --frozen python -m nox -s ducklake` passes, and no module it runs is
      skipped.
- [x] 1.2 Add the repository test asserting that the session's module tuple equals the test
      modules that name `DI_EFFECT_DUCKLAKE_CATALOG`. Verify: the test passes, and it fails when
      the tuple loses one of those modules.

## 2. The proof

- [ ] 2.1 Add the gate `ducklake-acceptance` to `.ethos/profile.toml` and name it in
      `proof.code_correctness_gates`. Verify: the full proof runs it and it passes, and
      `test_proof_gates.py` passes.
- [ ] 2.2 Run the repository's full proof through ETHOS on the final commit and verify that every
      gate passes.
- [x] 2.3 Run `openspec validate proof-runs-ducklake-acceptance --strict` and verify that it
      passes.

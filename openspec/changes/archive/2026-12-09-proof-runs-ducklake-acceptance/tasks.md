# Tasks

## 1. The acceptance session

- [x] 1.1 Add the root dependency group `ducklake` naming `di-effect-data[duckdb,pyarrow]`, and
      the `ducklake` Nox session that creates a SQLite catalog and a data directory under its
      report root, names both in the two environment variables, and runs the modules its tuple
      names. Verify: `uv run --frozen python -m nox -s ducklake` passes, and no module it runs is
      skipped.
- [x] 1.2 Add the repository test asserting that the session's module tuple equals the test
      modules that gate on `DI_EFFECT_DUCKLAKE_CATALOG`. Verify: the test passes, and it fails
      when the tuple loses one of those modules.
- [x] 1.3 Make the session read its own JUnit report and fail on a skipped test or on a target
      module that ran none. Verify: the run passes with every test executed, and it fails when the
      catalog variable is misspelt in the session's environment.

## 2. The conflict acceptance

- [x] 2.1 Make the contenders wait for each other's staged write instead of a fixed sleep, and
      make a refusal at stage fail the run rather than count as the catalog's conflict. Verify:
      the conflict modules pass, and their refusal now names the transaction's conflict.
- [x] 2.2 Confirm the acceptance is falsified by a catalog it cannot share. Verify: the conflict
      modules fail when the catalog names a DuckDB file, which a second process cannot attach.

## 3. The proof

- [x] 3.1 Add the gate `ducklake-acceptance` to `.ethos/profile.toml` and name it in
      `proof.code_correctness_gates`. Verify: the full proof runs it and it passes, and
      `test_proof_gates.py` passes.
- [x] 3.2 Run the repository's full proof through ETHOS on the final commit and verify that every
      gate passes.
- [x] 3.3 Run `openspec validate proof-runs-ducklake-acceptance --strict` and verify that it
      passes.

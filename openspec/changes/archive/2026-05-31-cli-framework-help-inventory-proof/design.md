# Design: CLI Framework Help Inventory Proof

---

## Decision

Keep `.config/tooling/repo/cli_framework.toml` as the single CLI framework decision owner and add a
structured `decision.migration_proof_gate` array. Each row states:

- a stable gate id;
- the semantic coverage token owned by that gate;
- the command-plane tool ids that prove the gate;
- the evidence scope the proof is expected to cover.

The checker validates structure against the existing command-plane registry instead of introducing a
new CLI migration manifest. This keeps the authority chain short:

```text
cli_framework.toml -> command-plane registry -> existing proof commands
```

## Gate Mapping

- `command-inventory-parity` maps to `docs.inventory.check`.
- `help-exit-code-parity` maps to `repo.check.cli.smoke`.
- `shell-completion-parity` maps to `repo.check.cli.completions`.
- `benchmark-evidence` maps to `test.benchmarks`, `test.benchmark.baseline`, and
  `test.benchmark.compare`.

The benchmark gate references the Python portability authority as its scope rather than duplicating
Python versions inside the CLI framework policy. The CLI framework policy says the migration needs
benchmark evidence over supported minors; the Python authority continues to own which minors those
are.

## Checker Placement

`repo check cli framework` already owns CLI framework drift. It will now report both direct
framework import violations and migration proof gate violations. Its fingerprint must include
`cli_framework.toml` so cached runs cannot skip after policy changes.

`repo check config ci-runtime-policy` already composes Python runtime, optional dependency, CLI
framework, and CI layout decisions. It will reuse the same structured gate checker so the runtime
policy gate proves the CLI migration boundary through the same mechanism.

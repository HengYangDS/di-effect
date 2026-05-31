# Design: CLI Framework Inventory Parity Proof

---

## Decision

Represent public CLI help parity as a tracked lock generated from the existing command-plane
inventory. The lock stores command identity, implementation source, help exit code, long options,
short options, and standalone `--version` advertisement. It deliberately omits full help prose and
terminal styling so the contract stays semantic and bounded.

## Authority Boundaries

- The command-plane registry remains the source of public CLI command identity.
- `.config/tooling/repo/cli_framework.toml` remains the source for CLI framework migration proof
  gates.
- `resources/locks/cli-help-contract.lock.json` is a generated proof artifact, not a policy file.
- CLI smoke remains the fast executable health gate; the help contract is the comparable migration
  snapshot.

## Rejected Alternatives

- Snapshot full help text: too noisy, terminal-width sensitive, and likely to create churn without
  improving migration decisions.
- Fold this into CLI smoke cache: the smoke cache is runtime acceleration state under `var/cache`,
  not tracked evidence.
- Start a Typer-to-Cyclopts migration in this batch: the policy still requires inventory, help,
  completion, exit-code, and benchmark proof before migration.

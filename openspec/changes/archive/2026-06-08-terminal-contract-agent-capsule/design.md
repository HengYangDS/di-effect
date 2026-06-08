# Design: Terminal Contract Agent Capsule

---

## Decision

Project a compact `TerminalAgentCapsule` payload from `TerminalArchitectureContract` instead of
creating a new registry or hand-maintained JSON authority.

The projection keeps:

- terminal public and implementation flow;
- subject cards with owner, allowed-root, proof command, and forbidden context refs;
- IR families with allowed backend and forbidden ownership facts;
- framework role membranes with support status, proof obligations, deletion tests, and agent budget
  notes;
- first style pilots for both rails; and
- hot-path proof-pack carrier decisions and benchmark ids.

The projection intentionally drops large or provider-shaped content. It carries refs, not logs,
chunks, samples, backend state, or generated provider payloads.

---

## Boundaries

- `di_effect_tooling.repo.architecture.runtime.terminal.agent_capsule` owns projection and
  validation.
- `di_effect_tooling.repo.architecture.cli.terminal_capsule` owns artifact writing and CLI options.
- `di_effect_tooling.repo.policy.checks.surfaces.governance.terminal.contract` owns the check
  collector.
- `di_effect_tooling.repo.policy.checks.cli.governance.terminal.contract` owns CLI/report wrapping.
- Command exposure stays in the command-plane registry extension layer.

The capsule is target-agent-context only. It is not an implementation fact, a Chronicle fact, a
provider registry, or a current-support claim.

---

## Alternatives

- Commit a generated capsule file as source truth. Rejected because it would create drift against
  the contract rows.
- Add capsule fields directly to `TerminalArchitectureContract`. Rejected because the contract
  already owns complete row facts; capsule shape is a consumer projection.
- Reuse full `TerminalArchitectureContract.to_dict()` for agents. Rejected because it forces agents
  to carry too much context and does not encode the token-efficient subset.

---

## Proof

- Unit tests validate capsule projection and count drift.
- CLI tests validate check-only and write modes.
- Governance check tests validate terminal-doc target-framework overclaim detection.
- Command-plane tests validate the new public commands are registered and visible.

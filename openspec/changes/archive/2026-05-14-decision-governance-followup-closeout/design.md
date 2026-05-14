# Design: Decision Governance Follow-up Closeout

---

## Core Shape

Decision records remain primary authority only in ADR/DEC primary files. Generated surfaces are
projections:

- README files get a small generated family summary table for navigation and freshness.
- Record tables stay in `adr-index.md` and `dec-index.md`.
- Dependency maps stay in family dependency-map files.
- Implementation-link registries keep authored forward rows and derived reverse rows.
- The cross-family graph renders edge summary and edge inventory as diagnostics.

## Version Guard

`decision-version-guard` uses `AUTO` by default. `AUTO` resolves to `HEAD` when the worktree has
changed primary ADR/DEC records, to `HEAD^` when the latest commit changed primary ADR/DEC records,
and otherwise to `HEAD`. Explicit `--base-ref` remains authoritative.

## Closeout

Local task closeout computes the diff from the primary checkout head before integration to final
`HEAD`. The report classifies changed decision surfaces into primary records, generated artifacts,
implementation-link registries, governance docs, metadata artifacts, ledger events, and risk labels.
This is a local evidence report; it does not publish task or integration branches.

## Lease Takeover

Forced stale-lease takeover validates the existing lease and force note before mutating state. The
new lease and lease-acquire event carry previous task, agent, checkout, branch, execution, TTL, age,
path, and takeover kind. Process presence remains diagnostic; the takeover path never terminates
local IDE, server, terminal, or chat processes.

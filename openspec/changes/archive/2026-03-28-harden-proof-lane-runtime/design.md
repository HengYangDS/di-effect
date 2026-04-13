# Design: Harden proof lane runtime

______________________________________________________________________

## Context

The repository already has the right proof surfaces, but the runtime contract drifted:

- hooks optimized for correctness yet still buffered output long enough to look dead;
- new-branch push evaluation treated unknown remote ancestry as unknown scope instead of deriving a
  conservative merge-base from the remote default head; and
- full policy mode preserved correctness but underused existing safe acceleration primitives; and
- changed-only policy runs resolved scope at the top level without reliably propagating that exact
  scope to nested checks.

The result was operator-visible latency spikes, avoidable long tails, and loss of trust in
`commit`, `push`, and `full` proof feedback.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- keep proof lanes observable under silence through streamed output, heartbeats, and optional
  bounded timeouts
- preserve changed-scope precision on new-branch pushes instead of degrading directly to unknown
  scope
- make nested policy checks consume the same explicit changed-scope contract that the parent run
  resolved
- let full policy mode reuse safe read-only parallelism and cache-backed overrides without
  weakening the full-scan contract
- keep Docker-first execution intact

**Non-Goals:**

- redesign the proof lane taxonomy or replace the existing hook or policy entrypoints
- convert semantic full-lane checks into optional best-effort checks

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change <slug>`
  - `openspec status --change <slug> --json`
  - `openspec validate --changes`

- Repo-local extensions retained:

  - `.githooks/pre-commit` and `.githooks/pre-push` orchestration
  - `scripts.run.run_policy` step metadata and batching rules
  - `di_effect_tooling.evidence.session.EvidenceSession`

- Rejected parallel workflow:

  - a separate host-only fast path for hooks, because it would fork runtime semantics away from the
    Docker-backed proof contract

______________________________________________________________________

## Decisions

- Decision: interactivity is a proof-lane contract, not a cosmetic improvement.
  Long-running commands must stream output when available and emit periodic liveness messages when
  output goes silent.
- Decision: full-mode acceleration is allowed only when scope is unchanged.
  Read-only parallel batches and cache-backed env overrides may run in `full` mode only when they
  preserve repo-wide proof coverage.
- Decision: new-branch push scope should be derived, not guessed.
  `pre-push` should resolve `refs/remotes/origin/HEAD`, compute a fork-point or merge-base, and
  diff against that base before widening to conservative behavior.
- Decision: changed scope should be materialized once per policy run.
  `run_policy --changed-only` should write its resolved file list to a manifest for nested checks,
  and non-scoped/full runs must clear inherited manifest state so repo-wide checks cannot
  accidentally narrow themselves.
- Decision: expensive semantic hooks stay opt-in for the interactive commit path.
  Default `pre-commit` behavior should skip selected high-cost hooks unless the operator explicitly
  reenables the heavy lane.

______________________________________________________________________

## Risks / Trade-offs

- Risk: cache-safe assumptions may be broader than reality.
  Mitigation: restrict full-mode reuse to the existing safe override set and validate through the
  full policy lane.
- Risk: timeout controls could terminate legitimately long commands.
  Mitigation: keep timeouts disabled by default and expose them only as explicit environment knobs.
- Risk: more selective pre-commit defaults may hide semantic issues until fuller lanes run.
  Mitigation: keep the full policy and pre-push lanes unchanged in scope and preserve explicit
  opt-ins for heavy commit-time enforcement.
- Risk: nested checks could observe a different scope than the parent policy run.
  Mitigation: materialize the parent diff once, pass it through the shared manifest env contract,
  and strip stale manifest env when repo-wide scope is required.

______________________________________________________________________

## Migration Plan

- land runtime changes and regression tests
- update operator guidance for heartbeat and timeout environment controls
- validate targeted unit tests, OpenSpec changes, `run_policy --mode fast --changed-only`, and
  `run_policy --mode full`

______________________________________________________________________

## Open Questions

- Should slow-step telemetry eventually feed automatic worker tuning for `full` mode, or remain an
  operator-tuned environment control?

# Design: Sync Work-Tracking Provider Contract

______________________________________________________________________

## Context

The repository already expresses work-tracking authority through
`.config/tooling/repo/work_tracking.toml`, MCP contract profiles through
`.config/tooling/mcp/assembly.toml`, and static validation through
`scripts/checks/check_work_tracking_provider_contract.py`. The residual problem is
not missing truth; it is missing enforcement. `run_policy` blocks on
control-plane-lock semantics but not on the provider contract, and the contract
checker does not yet prove that default/provider MCP mappings stay aligned with the
work-tracking policy.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Make work-tracking provider-contract drift blocking in everyday policy runs.
- Keep changed-scope proof routing MECE by naming the provider-contract surface
  explicitly.
- Enforce the existing MCP default/profile invariant directly in the checker.

**Non-Goals:**

- Change runtime work-tracking authority defaults.
- Collapse control-plane lock semantics and provider-contract semantics into one
  check.
- Introduce a parallel OpenSpec workflow outside the official change lifecycle.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`
  - `openspec status --change <slug> --json`
  - `openspec instructions <artifact> --change <slug> --json`
  - `openspec validate --changes`

- Repo-local extensions retained:

  - `scripts.checks.check_work_tracking_provider_contract` stays as the tracked
    executable proof for work-tracking policy/env/MCP alignment.
  - `scripts.run.run_policy` stays as the blocking policy lane.
  - `system/pivots.toml` stays as the universal-gate proof routing registry.

- Rejected parallel workflow:

  - Editing only code/tests without an active OpenSpec change was rejected because
    this is a governance/proof-surface change and should stay traceable through the
    standard change artifacts.

______________________________________________________________________

## Decisions

- Add a distinct `run_policy` step for the provider contract.
  Rationale: control-plane lock and provider-contract checks fail for different
  reasons and should remain separable in operator output.
- Add a distinct universal-gate proof set for provider-contract assets.
  Rationale: MCP assembly/env-example edits should trigger the narrower
  provider-contract proof without forcing the broader lock-semantics proof to own
  the entire surface.
- Extend the checker to validate `WORK_TRACKING_DEFAULT_MCP_PROFILE` and
  `WORK_TRACKING_MCP_PROFILE_BY_PROVIDER` against MCP contract profiles.
  Rationale: the live capability already describes the invariant; the checker should
  enforce it directly instead of depending only on hard-coded contract profile
  expectations.

______________________________________________________________________

## Risks / Trade-offs

- Risk: local policy runs may start failing on existing drift.
  Mitigation: the new step remains read-only and reports concrete broken contract
  edges.
- Risk: universal-gate plans gain one more proof set for work-tracking contract
  assets.
  Mitigation: path scopes stay narrow and contract-specific.

______________________________________________________________________

## Migration Plan

- Add the change artifacts, checker updates, and gating changes in one unit.
- Verify with targeted unit tests and `openspec validate --changes`.
- Leave runtime authority defaults untouched; no rollout or data migration is
  required.

______________________________________________________________________

## Open Questions

- None.

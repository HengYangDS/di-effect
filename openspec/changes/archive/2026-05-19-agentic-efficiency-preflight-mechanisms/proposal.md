# Change: agentic-efficiency-preflight-mechanisms

---

## Why

The previous strict-push work moved proof evidence earlier, but repeated iteration costs still show
up as late and weakly classified failures: local artifact sinks can be missing in fresh task
worktrees, strict-push gates report command failures without a compact cause family, OpenSpec
archive can unintentionally shrink live specs, and taxonomy metadata still contains stale or weak
purpose entries.

This change front-loads those repeated failure classes into machine-readable preflight posture so
agents spend less time on backtracking and less context on broad repo search.

## What Changes

- Add strict-push failure families to promotion-readiness gate metadata and summary output.
- Surface local artifact sink readiness from the existing promotion-readiness artifact graph.
- Add a repo-local OpenSpec live-spec diff guard that blocks accidental scenario deletion unless a
  changed OpenSpec delta explicitly declares removed or renamed requirements.
- Add that live-spec diff guard to promotion-readiness so strict-push catches it before publication.
- Improve taxonomy current-truth metadata for stale `TBD` capability purposes and routing clarity.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=strict-push-preflight-classification; reuse=extend; change=proof
  lanes must expose failure families and local artifact sink posture before strict push;
  facet:lifecycle=validation,runtime
- `openspec-validation`: subject=live-spec-diff-guard; reuse=extend; change=repo-local OpenSpec
  validation must block accidental live spec scenario deletion after archive;
  facet:lifecycle=archive,validation
- `taxonomy-governance`: subject=capability-taxonomy-current-truth; reuse=extend; change=taxonomy
  metadata must avoid stale placeholder purposes and expose clearer routing boundaries;
  facet:lifecycle=authoring,validation
- `agent-surface-contracts`: subject=agentic-preflight-continuation; reuse=extend; change=agent
  continuation payloads should expose compact failure categories and local setup posture;
  facet:lifecycle=runtime

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/promotion_readiness*.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/cli/checks/`
  - `tests/unit/di_effect_tooling/repo/autonomy/test_promotion_readiness.py`
  - `tests/unit/di_effect_tooling/repo/openspec_spec/cli/`
  - `openspec/specs/*/capability.toml`

- Interfaces, migrations, or operational risks:

  - Promotion-readiness JSON gains additive failure classification and local artifact sink fields.
  - Promotion-readiness summary gains compact failed-class and local-sink lines.
  - A new `di-effect repo openspec check live-spec-diff` command is added to the canonical command
    plane.
  - The new OpenSpec guard is repo-local and additive; official OpenSpec lifecycle semantics remain
    the authority.

## Non-Goals

- Upgrading OpenSpec beyond the official release available on 2026-05-19.
- Changing current current runtime line support boundaries.
- Adding provider execution, mutation runtime, rollback adapters, or target backend execution.

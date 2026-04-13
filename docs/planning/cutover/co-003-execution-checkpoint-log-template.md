# Execution Checkpoint Log Template

- **Status**: Active
- **Last Updated**: 2026-03-09
- **Reference map**: [Planning Index](../README.md)
- **Back**: [Enterprise Cutover Planning](README.md)
- **Owner**: Architecture Committee

## Purpose

Provide a stable template for cross-dialog checkpoint capture and recovery.

______________________________________________________________________

## Template

```markdown
Checkpoint: <checkpoint-id>

- Timestamp: <UTC ISO8601>
- Owner: <login-or-team>
- Branch: <branch-name>
- Stage: <stage-id>
- Status: <green|yellow|red>

## Work Ledger

- In Progress:
- Blocked:
- Next Action:

## Spec Ledger

- Updated:
- Pending:
- Required Links:

## Validation Ledger

- Last Gate Run:
- Gate Result:
- Evidence Paths:

## Handoff

- Last Completed Step:
- Recovery Start Step:
- Rollback Hint:
```

______________________________________________________________________

## Usage Rules

- Store each checkpoint under `var/evidence/rollout/checkpoints/`.
- Use UTC timestamps only.
- Keep one checkpoint file per state transition.
- Never overwrite prior checkpoints.

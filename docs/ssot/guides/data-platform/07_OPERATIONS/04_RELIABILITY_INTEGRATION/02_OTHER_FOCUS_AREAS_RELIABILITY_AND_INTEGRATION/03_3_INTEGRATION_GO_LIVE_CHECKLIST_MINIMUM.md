# 3. Integration Go-Live Checklist (Minimum)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Provide a minimal, repeatable go-live path for integrations.

| Step | Action                                  | Evidence                     |
| ---- | --------------------------------------- | ---------------------------- |
| 1    | register catalog + schema               | catalog entry visible        |
| 2    | enable lineage emit                     | lineage graph renders        |
| 3    | enable quality checks + thresholds      | quality report pass          |
| 4    | validate audit sink + access controls   | audit events received        |
| 5    | set SLOs (`obs.*`, `sla.*`)             | dashboard green              |
| 6    | run PIT/backfill replay (if applicable) | replay diff within threshold |

Notes:

- Use Integration Acceptance Checklist (Minimum) for minimum acceptance evidence (see
  [19_INTEGRATION_ACCEPTANCE_CHECKLIST_MINIMUM.md](../../../90_APPENDIX/19_INTEGRATION_ACCEPTANCE_CHECKLIST_MINIMUM.md)).
- Use Signal Dictionary (Minimal) for signal dictionary (see
  [20_SIGNAL_DICTIONARY_MINIMAL.md](../../../90_APPENDIX/20_SIGNAL_DICTIONARY_MINIMAL.md)).
- Keep a rollback plan and a single owner (`ownership.team`).
- Use Canary and Rollback Template (Minimal) for canary/rollback template (see
  [24_CANARY_AND_ROLLBACK_TEMPLATE_MINIMAL.md](../../../90_APPENDIX/24_CANARY_AND_ROLLBACK_TEMPLATE_MINIMAL.md)).

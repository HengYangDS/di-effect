# 03 Metadata and Runbooks: Drill Checklist

## 3.3 Replay/Degrade/Rollback Drill Checklist

| Drill | Frequency | Goal | Acceptance |
| --- | --- | --- | --- |
| L1 hot path replay | monthly | stable patch mechanism | PIT gap = 0 (see 4.7) |
| Schema rollback | quarterly | rollback is executable | within P1 window (see 6.1) |
| Access revoke | monthly | audit and revoke | within P0 window (see 6.1) |
| Hot/cold migration | semi-annual | cost control | no query degradation |

Notes:

- Drill outputs enter runbook records.
- Include both peak and off-peak sessions.
- Drill evidence supports release gates in 4.7 and chaos drills in 9.4.

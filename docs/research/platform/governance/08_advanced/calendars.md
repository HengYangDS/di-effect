# 08 ML and Research Governance: Calendars and Rolls

- **Last Updated**: 2026-02-20

______________________________________________________________________

## GOV-08.03 Cross-Market Calendars and Contract Rolls

Goal: unify trading days and continuous contract semantics.

Suggested tables:

- `calendar`(trade_date, exch, tz, session_start, session_end).
- `contract_roll`(underlying, roll_date, front, next, rule).

Roll rules (example):

| Asset | Rule                      | Notes                                             |
| ----- | ------------------------- | ------------------------------------------------- |
| IF    | roll N days before expiry | N=`policy.roll.days_before_expiry`                |
| CU    | volume-based switch       | volume share above `policy.roll.volume_share_pct` |
| FX    | no roll                   | continuous quotes                                 |

Notes:

- `roll_date` follows `calendar`.
- Continuous contracts retain original contract fields for traceability.
- Resolve roll thresholds via domain policy and data owner approval.

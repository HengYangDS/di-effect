# 02 Access and Standards: Quality Gates

- **Last Updated**: 2026-02-20

______________________________________________________________________

## GOV-02.03 Quality Gate Thresholds (By Data Type)

| Type          | Key check      | Threshold source  | Failure action   |
| ------------- | -------------- | ----------------- | ---------------- |
| tick/snapshot | dedup ratio    | SSOT Appendix Q.2 | block publish    |
| tick/snapshot | out-of-order   | SSOT Appendix Q.2 | trigger replay   |
| minute        | gap ratio      | SSOT Appendix Q.2 | patch backfill   |
| daily         | row drift      | SSOT Appendix Q.2 | quarantine       |
| fundamentals  | critical nulls | SSOT Appendix Q.2 | block publish    |
| news          | dedup ratio    | SSOT Appendix Q.2 | degrade to alert |

Notes:

- Thresholds are defined in SSOT Appendix Q.2: `../../../../ssot/guides/data-platform/90_APPENDIX.md`.
- Thresholds should be refined by asset class and venue.
- Gold datasets block on violations; Silver/Bronze can degrade.
- Use SSOT Appendix Q.2 as the canonical quality gate list; this table is an index.

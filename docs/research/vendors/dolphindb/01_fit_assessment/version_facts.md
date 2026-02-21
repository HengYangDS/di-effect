# 01 Overview and Fit: Version Facts and Limits

## DDB-01.09 Version Facts and Limits (Baseline)

| Area            | Fact                     | Value          | Notes                                                                                                            |
| --------------- | ------------------------ | -------------- | ---------------------------------------------------------------------------------------------------------------- |
| Server baseline | version                  | 3.00.4         | release date 2025-09-05                                                                                          |
| Compatibility   | level                    | Level 2        | compatible with 3.00.3                                                                                           |
| SDK baseline    | Python API release notes | 3.0.3          | latest published Python API notes in DDB-90.01.05 in `docs/research/vendors/dolphindb/sections/90_references.md` |
| SDK baseline    | Python support           | 3.13 supported | 3.6 and 3.7 dropped in 3.0.3 notes                                                                               |
| SDK baseline    | Java API                 | 3.00.4         | align with server baseline                                                                                       |
| Plugin baseline | plugins                  | 3.00.0         | align with server baseline                                                                                       |
| Milestones      | Streaming SQL            | 3.00.4         | baseline milestone                                                                                               |
| Milestones      | CEP                      | 3.00.0         | baseline milestone                                                                                               |
| Limits          | `unifiedExpr` parameters | 1024           | verify on each upgrade                                                                                           |

Notes:

- Treat this section as the single baseline reference for versioned facts.
- Revalidate on upgrades and update DDB-01.02 in `docs/research/vendors/dolphindb/sections/01_overview_summary.md` and any versioned references.
- Keep limits in sync with official release notes.
- Keep plugin versions aligned with server versions and enforce consistency per DDB-90.01.06 in `docs/research/vendors/dolphindb/sections/90_references.md`.

______________________________________________________________________

## DDB-01.09.01 Baseline Change Log (Research)

| Date       | Change               | Notes                                               |
| ---------- | -------------------- | --------------------------------------------------- |
| 2026-02-11 | Baseline captured    | Initial research snapshot.                          |
| 2026-02-12 | References refreshed | Aligned plugin and API references to official docs. |

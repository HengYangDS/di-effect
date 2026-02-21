# 06 Implementation Delivery Readiness: Organizational RACI

- **Last Updated**: 2026-02-20

______________________________________________________________________

## DDB-06.03 Organizational RACI

- Data team: modeling and quality standards.
- Platform team: cluster operations and performance.
- Quant team: factor logic and downstream consumption.
- Security team: access policy and audit controls.

### DDB-06.03.01 Responsibility matrix (simplified)

| Role              | L1                  | L2                      | L3                | Notes             |
| ----------------- | ------------------- | ----------------------- | ----------------- | ----------------- |
| Platform          | SLA/resources       | orchestration/stability | archive/replay    | shared runbooks   |
| Data engineering  | capture/processing  | patch/clean             | PIT/CDC           | data correctness  |
| Research/analysis | validation/feedback | quality acceptance      | factor validation | business sign-off |
| Operations        | monitoring/alerts   | monitoring/alerts       | monitoring/alerts | on-call coverage  |

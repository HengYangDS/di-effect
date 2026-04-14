---
Status: stable
Date: 2026-04-14
---

# Implementation Delivery Readiness: Organizational RACI

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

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
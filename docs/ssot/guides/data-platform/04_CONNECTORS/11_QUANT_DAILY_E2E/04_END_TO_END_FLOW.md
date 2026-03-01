# End-to-End Flow

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](../11_QUANT_DAILY_E2E.md)

> **Section Goal**: Make the batch flow explicit from snapshot to PIT to factor export.

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Start([MySQL Snapshot]) --> Diff["CDC Diff"]
 Diff --> Zipper["PIT Merge"]
 Zipper --> Ods["Zipper ODS"]
 Ods --> Factor["Factor Calc"]
 Factor --> Csv["CSV Sink"]
 Ods --> Ddb["DolphinDB"]
 Factor --> Ddb
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#1e1b4b
 class Start step
 class Diff,Zipper,Ods,Factor,Csv,Ddb step
 class Start terminal
```

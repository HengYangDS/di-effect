---
subject: di-effect:decision:dr-0015:appendix
role: explanation
state: canonical
relations:
  part_of: ../../decisions/dr-0015-opentelemetry.md
---

# DR-0015 Appendix

This page holds the boundary diagram of [DR-0015](../../decisions/dr-0015-opentelemetry.md). It illustrates the
decision and adds nothing to it. The code owns the real behavior: `OpenTelemetryPlugin` in
[`plugins/opentelemetry.py`](../../../packages/di-effect-observability/src/di_effect_observability/plugins/opentelemetry.py).

## Architecture boundary

The plugin takes its tracer and its meter from the OpenTelemetry API. It configures no provider and
no exporter, so the application owns the pipeline that the events reach.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["di-effect-core"]
 direction TB
 Hooks["Obs hooks"]:::core
 end
 subgraph Plugin["Plugin"]
 direction TB
 OTel["OTel plugin"]:::boundary
 SDK["OTel API/SDK"]:::boundary
 OTel --> SDK
 end
 Hooks --> OTel
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
```

# Release Event Stream - Publish and Rollback

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Make release lifecycle auditable with minimal, stable events.

Key takeaways:

- Release events are signals, not metadata keys.
- Events are emitted by adapters or CI gates.

| Event                    | When          | Required fields                                    |
| ------------------------ | ------------- | -------------------------------------------------- |
| `release.proposed`       | pre-gate      | `release.version`, `script.hash` (registry), `env` |
| `release.canary.started` | canary start  | `release.version`, `run_id`, `env`                 |
| `release.promoted`       | prod promote  | `release.version`, `env`, `actor`                  |
| `release.blocked`        | gate fail     | `release.version`, `reason`, `env`                 |
| `release.rolled_back`    | rollback      | `release.version`, `prior.version`, `env`          |
| `release.finalized`      | stable window | `release.version`, `env`, `time`                   |

Rules:

- Always include `release.version` and the script registry hash (`script.hash`) where available.
- Capture `reason` for blocked or rollback events.

Release and rollback runbook (compact):

| Step      | Action                 | Signal             | Fallback      |
| --------- | ---------------------- | ------------------ | ------------- |
| Preflight | lock config + validate | policy lint pass   | stop          |
| Canary    | run small window       | `quality.pass`     | rollback      |
| Monitor   | check SLA + lineage    | `data.freshness.s` | freeze        |
| Promote   | pin version            | `release.version`  | rollback      |
| Rollback  | re-pin prior           | `release.version`  | manual replay |

Release acceptance checklist (compact):

| Check     | Signal                 | Pass          | Action           |
| --------- | ---------------------- | ------------- | ---------------- |
| Quality   | `quality.pass`         | true          | promote          |
| Lineage   | `lineage.emitted`      | true          | promote          |
| Freshness | `data.freshness.s`     | \<= SLA       | promote          |
| Data map  | `data.map.index.lag_s` | \<= SLA       | promote          |
| Cost      | cost per row           | within budget | optimize         |
| Audit     | `audit.sink`           | present       | block if missing |

Acceptance signal map:

| Domain    | Signal                 | Source          | Gate     |
| --------- | ---------------------- | --------------- | -------- |
| Quality   | `quality.pass`         | quality adapter | block    |
| Lineage   | `lineage.emitted`      | lineage adapter | block    |
| Freshness | `data.freshness.s`     | obs             | warn     |
| Data map  | `data.map.index.lag_s` | index job       | warn     |
| Cost      | cost per row           | finops          | optimize |

Governance exception flow (minimal):

| Step    | Action            | Approval | Audit              |
| ------- | ----------------- | -------- | ------------------ |
| Request | submit exception  | owner    | `access.requested` |
| Review  | risk assessment   | security | `access.reviewed`  |
| Grant   | time-bound access | admin    | `access.granted`   |
| Expire  | auto revoke       | system   | `access.revoked`   |

Release runbook flow:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph Preflight["Preflight"]
 direction LR
 A["Preflight Validate"]
 end
 subgraph Canary["Canary"]
 direction LR
 B["Canary Run"]
 C{Quality Pass}
 D["Rollback Version"]
 end
 subgraph Observe["Observe"]
 direction LR
 E["Monitor SLA"]
 F{Stable}
 end
 subgraph Promote["Promote"]
 direction LR
 G["Promote Release"]
 H["Record Audit"]
 end

 A --> B --> C
 C -->|No| D
 C -->|Yes| E --> F
 F -->|No| D
 F -->|Yes| G --> H

 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 class A,B,D,E,G,H step
 class C,F decision
```

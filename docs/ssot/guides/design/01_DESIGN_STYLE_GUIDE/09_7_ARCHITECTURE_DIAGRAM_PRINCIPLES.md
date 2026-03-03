# Architecture Diagram Principles

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Design Document Style Guide](../01_DESIGN_STYLE_GUIDE.md)

## Layering

- **Swimlane layout** (`flowchart LR` + subgraph `TB`): architecture boundaries
  (Core/Boundary/User).
- **Horizontal layout** (`flowchart LR`): data flow and pipelines.
- **Five-layer architecture** (Result -> Injector): use **horizontal layout** (`flowchart LR`) to
  show execution flow.
- **Vertical layout** (`flowchart TB`): hierarchy and call stack.

### Node Count

| Diagram Type | Nodes | Reason                    |
| ------------ | ----- | ------------------------- |
| Overview     | 3-5   | Highlight core concepts   |
| Detail       | 6-12  | Show full flow            |
| Interaction  | 2-4   | Focus on key interactions |

### Naming Rules

- **Node names**: noun phrases, 2-3 words.
- **Edge labels**: verbs or prepositions, 1-2 words.
- **Avoid**: `<` `>` comparison symbols, long sentences, implementation details.

### Full Example

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 24, "padding": 4, "rankSpacing": 28}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph L1["Effect"]
 direction TB
 E1["Effect Runtime"]
 E2["Effect Monad"]
 E3["Error Handler"]
 end
 subgraph L2["Computation"]
 direction TB
 C1["Computation Graph"]
 C2["Lazy Evaluator"]
 C3["Resource Manager"]
 end
 subgraph L3["DI"]
 direction TB
 D1["Injector"]
 D2["ThreadSafe Inj"]
 D3["Async Injector"]
 end
 subgraph L4["Extension"]
 direction TB
 X1["Observability"]
 X2["Serialization"]
 X3["Orchestration"]
 end
 E3 --> C1
 C3 --> D1
 D3 --> X1
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 classDef layer3 fill:#eeeeee,stroke:#757575,stroke-width:2px,color:#212121
 classDef highlight fill:#e8eaf6,stroke:#5c6bc0,stroke-width:2px,color:#1a237e
 class E1,E2,E3 layer1
 class C1,C2,C3 layer2
 class D1,D2,D3 layer3
 class X1,X2,X3 highlight
```

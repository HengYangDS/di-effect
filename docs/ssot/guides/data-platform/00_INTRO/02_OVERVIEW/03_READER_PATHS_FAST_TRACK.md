# Reader Paths - Fast Track

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [Data Platform Overview](../02_OVERVIEW.md)

- **Adapter implementer**: ADR-035 Decision + Contract Clarifications. Guide sections: Local Run

  Parity, Runtime Context Normalization, Policy Conflict Resolution, Adapter Template.

- **DSL author**: ADR-034 Decision + Contract Clarifications; guide sections on Minimal DSL
  Template, Step Rules, and Policy Conflict Resolution.

- **Platform owner**: guide sections on CI gates, promotion gates, governance, and acceptance
  checklists; ADR-020 for extension boundaries.

- **Reviewer**: ADR-034/035 acceptance gates + guide acceptance checklist; verify determinism,
  parity, and runtime semantics alignment.

Reader guide convention: Use the "Reader guide" line as a quick hint. Unless noted, validation
follows the policy registry.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
subgraph Roles["Roles"]
 direction LR
 R1["Adapter owner"]
 R2["DSL author"]
 R3["Platform owner"]
 R4["Reviewer"]
end

 R1 --> A1["ADR-035"]
 R1 --> A2["Local Run Parity"]
 R1 --> A3["Context Normalize"]
 R1 --> A4["Adapter Template"]

 R2 --> B1["ADR-034"]
 R2 --> B2["Minimal DSL"]
 R2 --> B3["Step Rules"]
 R2 --> B4["Policy Conflict"]

 R3 --> C1["CI+Promotion"]
 R3 --> C2["Governance"]
 R3 --> C3["Acceptance"]

 R4 --> D1["ADR-034/035 Gates"]
 R4 --> D2["Determinism+Parity"]
 R4 --> D3["Runtime Alignment"]
```

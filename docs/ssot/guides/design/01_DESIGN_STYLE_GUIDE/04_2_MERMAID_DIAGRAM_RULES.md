# Mermaid Diagram Rules

- **Status**: Active
- **Last Updated**: 2026-03-03
- **Reference map**: [Design Document Style Guide](../01_DESIGN_STYLE_GUIDE.md)

Baseline compatibility: Mermaid 9.1.7. Prefer minimal syntax and avoid renderer-specific features.
Approved diagram types are limited to the table below; newer types
(mindmap/timeline/quadrant/sankey) are not used in this repo.

## Diagram Types - v9.1.7 Approved

| Scenario                                     | Mermaid Type      | Default Layout       | Notes                                       |
| -------------------------------------------- | ----------------- | -------------------- | ------------------------------------------- |
| Architecture boundaries (Core/Boundary/User) | `flowchart`       | `LR` + subgraph `TB` | Swimlane layout, connect nodes across lanes |
| Layered architecture / hierarchy             | `flowchart`       | `TB`                 | Use short labels and 3-5 layers             |
| Five-layer architecture (Result -> Injector) | `flowchart`       | `LR`                 | Linear flow, keep 5 nodes                   |
| Decision trees                               | `flowchart`       | `LR`                 | Keep depth \<= 4                            |
| Process steps / pipelines                    | `flowchart`       | `LR`                 | Prefer linear flow                          |
| Interaction flow                             | `sequenceDiagram` | N/A                  | Use `autonumber`, \<= 10 participants       |
| State/lifecycle                              | `stateDiagram-v2` | N/A                  | Group with composite states                 |
| Class structure                              | `classDiagram`    | N/A                  | Show only key fields                        |
| Data schema                                  | `erDiagram`       | N/A                  | Keep entities \<= 8                         |
| Roadmap / phases                             | `gantt`           | N/A                  | **No init line** in v9.1.7                  |
| Compliance checklist                         | `requirement`     | N/A                  | Map requirement -> test                     |
| Branch/release flow                          | `gitgraph`        | N/A                  | Keep branches \<= 4                         |
| Proportions                                  | `pie`             | N/A                  | Use only when numbers matter                |
| User journey                                 | `journey`         | N/A                  | \<= 5 steps per section                     |

### Color Palette - Soft Tones

| Type        | Fill      | Stroke    | Stroke Width | Use             |
| ----------- | --------- | --------- | ------------ | --------------- |
| `layer1`    | `#fafafa` | `#424242` | `2px`        | Core layer      |
| `layer2`    | `#f5f5f5` | `#616161` | `2px`        | Middle layer    |
| `layer3`    | `#eeeeee` | `#757575` | `2px`        | Outer layer     |
| `step`      | `#f8fafc` | `#334155` | `2px`        | Process steps   |
| `decision`  | `#fff7ed` | `#f59e0b` | `2px`        | Decision nodes  |
| `terminal`  | `#eef2ff` | `#6366f1` | `2px`        | Start/End nodes |
| `highlight` | `#e8eaf6` | `#5c6bc0` | `2px`        | Emphasis        |
| `warning`   | `#fff8e1` | `#ffa000` | `2px`        | Warning         |

**Example code**:

```mermaid
%%{init: {"theme": "base", "flowchart": {"nodeSpacing": 36, "rankSpacing": 44, "padding": 8, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontFamily": "Segoe UI, Arial, sans-serif", "fontSize": "12px", "lineColor": "#475569"}}}%%
flowchart TB
 L1["Layer 1"]
 L2["Layer 2"]
 L3["Layer 3"]
 L1 --> L2 --> L3
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 classDef layer3 fill:#eeeeee,stroke:#757575,stroke-width:2px,color:#212121
 class L1 layer1
 class L2 layer2
 class L3 layer3
```

### Flowchart Rules

- Prefer repo-level Mermaid config (`.config/lint/markdown/mermaid.json`) for consistent spacing and
  typography across docs. The repo default uses `flowchart.defaultRenderer = elk`.

- Use the standard init line only when a diagram requires a local override:

  ```text
  %%{init: {"theme": "base", "flowchart": {"nodeSpacing": 36, "rankSpacing": 44, "padding": 8, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontFamily": "Segoe UI, Arial, sans-serif", "fontSize": "12px", "lineColor": "#475569"}}}%%
  ```

- Fast doc checks on changed files reject inline `theme: "neutral"` to prevent regressions; migrate
  to `theme: "base"` when local init is still needed.

- For visual A/B layout review before large edits, run:
  `python -m scripts.run.run_mermaid_layout_compare --root examples examples/README.md`
  then compare SVG artifacts under `var/artifacts/docs/mermaid/layout-compare/dagre` and
  `var/artifacts/docs/mermaid/layout-compare/elk`.
  The compare runner strips inline `flowchart.defaultRenderer` during A/B rendering by default, so
  repeated optimization runs do not oscillate between apply and rollback.
  With `--compare-cache`, it also preserves renderer output directories and skips unchanged blocks,
  so repeated fast-gate runs stay near O(changed Mermaid blocks). Cache lifecycle is scope-aware:
  stale artifacts for files in the current scope are pruned automatically, while other scope caches
  are retained.

- For architecture-grade diagram planning (design-first, open-source), prefer LikeC4 as the
  authoring source and generate Mermaid from it:
  `python -m scripts.run.run_diagram_design_workflow --models-dir tools/likec4/models`
  The workflow is autonomous: it generates available candidates (wasm, optional dot), scores each
  candidate with readability heuristics (density, back-edges, long labels, hubs), auto-selects the
  best one, and writes the result to `var/artifacts/docs/mermaid/likec4_best/` with a report at
  `var/artifacts/docs/diagram-design/report.json` and a showcase page at
  `var/artifacts/docs/diagram-design/SHOWCASE.md`.
  After Mermaid A/B render comparison, it also runs SVG geometry scoring (overlap/crossing/coverage/
  aspect) and writes selected best-renderer artifacts to
  `var/artifacts/docs/mermaid/layout-compare/best/`.
  It also writes
  `var/artifacts/docs/diagram-design/replacement_manifest.json` to map each best SVG artifact
  back to source markdown file and Mermaid block index/start line for bulk replacement automation.

- For agentic end-to-end automation (generate -> decide -> apply -> verify), run:

  ```bash
  python -m scripts.run.run_agentic_mermaid_pipeline --run-workflow --apply --checks docs examples README.md
  ```

  It applies manifest-driven per-block renderer overrides automatically and writes
  `var/artifacts/docs/diagram-design/agentic_pipeline_report.json`.

- For merge-request fast gate (no manual review step), run:

  ```bash
  python -m scripts.run.run_agentic_mermaid_ci_gate --run-workflow --workflow-skip-likec4 --compare-cache --max-warnings 0
  ```

  It scopes to changed markdown files under `docs/`, `examples/`, and root `README.md`, then fails
  when pending Mermaid override diffs remain or warning count exceeds the threshold.
  Optional performance gate: add `--max-workflow-seconds <N>` to fail fast on workflow latency
  regressions in CI.
  In CI + `--compare-cache` mode, when no explicit threshold is set, fast gate defaults to
  `6.0s` and can be overridden by env `DI_EFFECT_MERMAID_MAX_WORKFLOW_SECONDS`.
  Fast gate also keeps rolling history at
  `var/artifacts/docs/diagram-design/workflow_seconds_history.json` and can auto-raise threshold
  from recent samples when baseline runtime is sustainably above default. Adaptive tuning knobs:
  `DI_EFFECT_MERMAID_ADAPTIVE_MIN_SAMPLES`, `DI_EFFECT_MERMAID_ADAPTIVE_WINDOW`,
  `DI_EFFECT_MERMAID_ADAPTIVE_TRIM_RATIO`, `DI_EFFECT_MERMAID_ADAPTIVE_MIN_SECONDS`,
  `DI_EFFECT_MERMAID_ADAPTIVE_MAX_SECONDS`, `DI_EFFECT_MERMAID_HISTORY_LIMIT`.

- For periodic full-scope Mermaid audit (schedule/manual), run:

  ```bash
  python -m scripts.run.run_agentic_mermaid_pipeline --run-workflow --workflow-skip-likec4 --dry-run --fail-on-pending --max-warnings 0 --compare-root . --no-compare-cache docs examples README.md
  ```

  It performs a repo-scope dry-run quality gate to catch drift that may be missed by changed-file
  gating.

- Architecture boundary diagrams use **swimlane layout**: `flowchart LR` + subgraph `direction TB`.

- Subgraph labels \<= 12 characters; if longer, shorten to one word.

- Connect **nodes across lanes**, avoid linking subgraph IDs.

- Subgraph nesting depth \<= 2.

- Node IDs in English, display text in `["]`.

- Avoid `<` or `>` in labels; use words like "less than" or "greater than".

Avoid HTML line breaks in Mermaid labels. Keep labels single-line; shorten, split nodes, or add a
legend if needed.

**Continued**:

- Keep labels short (\<= 18 chars). If text crowds edges, simplify or adjust spacing by +4 to +8
  (`nodeSpacing`, `rankSpacing`).
- Keep edge labels short.

### Mermaid Example

```mermaid
%%{init: {"theme": "base", "flowchart": {"nodeSpacing": 36, "rankSpacing": 44, "padding": 8, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontFamily": "Segoe UI, Arial, sans-serif", "fontSize": "12px", "lineColor": "#475569"}}}%%
flowchart LR
 Start([Input]) --> Normalize["Normalize names"]
 Normalize --> Validate{Valid?}
 Validate -->|Yes| Emit["Emit Result"]
 Validate -->|No| Fix["Fix or Reject"]
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 class Start,Normalize,Emit,Fix step
 class Validate decision
```

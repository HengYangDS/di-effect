# Design Document Style Guide

- **Version**: 1.26
- **Last Updated**: 2026-03-27
- **Status**: Active
- **Reference map**: [Design Guides Index](README.md)

> This guide aligns with [Guidelines: Quick Reference (Docs
> Mirror)](../../../rules/guidelines/quick_reference.md).
> SSOT/MECE/DRY are the core principles.

## Section Index

This document is split into focused sections:

- [Table of Contents](#table-of-contents)
- [Page Layout](#page-layout)
- [Section Title](#section-title)
- [Mermaid Diagram Rules](#mermaid-diagram-rules)
- [Table Rules](#table-rules)
- [Content Blocks](#content-blocks)
- [Code Blocks](#code-blocks)
- [ADR Document Standards](#adr-document-standards)
- [Architecture Diagram Principles](#architecture-diagram-principles)
- [Document Quality Checklist](#document-quality-checklist)
- [FAQ](#faq)
- [Version History](#version-history)

For cross-links and navigation, use the section index above.

______________________________________________________________________

## Table of Contents

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Design Document Style Guide](design-style-guide.md)

| Section                              | Link                                                                                               |
| ------------------------------------ | -------------------------------------------------------------------------------------------------- |
| Page Layout                          | [Page Layout](design-style-guide.md#page-layout)                                                   |
| Document Structure (Pyramid)         | [Document Structure (Pyramid)](design-style-guide.md#document-structure---pyramid)                 |
| Standard Section Template (Optional) | [Standard Section Template (Optional)](design-style-guide.md#standard-section-template---optional) |
| Information Density                  | [Information Density](design-style-guide.md#information-density)                                   |
| Document Naming and Series Labels    | [Document Naming and Series Labels](design-style-guide.md#document-naming-and-series-labels)       |
| Doc Registry and Doc IDs             | [Doc Registry and Doc IDs](design-style-guide.md#doc-registry-and-doc-ids)                         |
| Mermaid Diagram Rules                | [Mermaid Diagram Rules](design-style-guide.md#mermaid-diagram-rules)                               |
| Diagram Types                        | [Diagram Types](design-style-guide.md#diagram-types---v917-approved)                               |
| Color Palette (Soft Tones)           | [Color Palette (Soft Tones)](design-style-guide.md#color-palette---soft-tones)                     |
| Flowchart Rules                      | [Flowchart Rules](design-style-guide.md#flowchart-rules)                                           |
| Mermaid Example                      | [Mermaid Example](design-style-guide.md#mermaid-example)                                           |
| Table Rules                          | [Table Rules](design-style-guide.md#table-rules)                                                   |
| Format                               | [Format](design-style-guide.md#format)                                                             |
| Table Example                        | [Table Example](design-style-guide.md#table-example)                                               |
| Content Blocks                       | [Content Blocks](design-style-guide.md#content-blocks)                                             |
| Lead-in                              | [Lead-in](design-style-guide.md#lead-in)                                                           |
| Tip                                  | [Tip](design-style-guide.md#tip)                                                                   |
| Warning                              | [Warning](design-style-guide.md#warning)                                                           |
| Code Blocks                          | [Code Blocks](design-style-guide.md#code-blocks)                                                   |
| Basic Rules                          | [Basic Rules](design-style-guide.md#basic-rules)                                                   |
| Code Example                         | [Code Example](design-style-guide.md#code-example)                                                 |
| ADR Document Standards               | [ADR Document Standards](design-style-guide.md#adr-document-standards)                             |
| Standard Structure                   | [Standard Structure](design-style-guide.md#standard-structure)                                     |
| Title Rules                          | [Title Rules](design-style-guide.md#title-rules)                                                   |
| Full Template                        | [Full Template](design-style-guide.md#full-template)                                               |
| Architecture Diagram Principles      | [Architecture Diagram Principles](design-style-guide.md#architecture-diagram-principles)           |
| Layering                             | [Layering](design-style-guide.md#layering)                                                         |
| Node Count                           | [Node Count](design-style-guide.md#node-count)                                                     |
| Naming Rules                         | [Naming Rules](design-style-guide.md#naming-rules)                                                 |
| Full Example                         | [Full Example](design-style-guide.md#full-example)                                                 |
| Document Quality Checklist           | [Document Quality Checklist](design-style-guide.md#document-quality-checklist)                     |
| Content Completeness                 | [Content Completeness](design-style-guide.md#content-completeness)                                 |
| Visual Quality                       | [Visual Quality](design-style-guide.md#visual-quality)                                             |
| Professionalism                      | [Professionalism](design-style-guide.md#professionalism)                                           |
| FAQ                                  | [FAQ](design-style-guide.md#faq)                                                                   |
| How to Handle Complex Architecture?  | [How to Handle Complex Architecture?](design-style-guide.md#how-to-handle-complex-architecture)    |
| Table Too Wide?                      | [Table Too Wide?](design-style-guide.md#table-too-wide)                                            |
| Code Example Too Long?               | [Code Example Too Long?](design-style-guide.md#code-example-too-long)                              |
| Mermaid Errors                       | [Mermaid Errors](design-style-guide.md#mermaid-errors)                                             |
| Mermaid Label Length Lint            | [Mermaid Label Length Lint](design-style-guide.md#mermaid-label-length-lint)                       |
| Version History                      | [Version History](design-style-guide.md#version-history)                                           |

______________________________________________________________________

## Page Layout

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Design Document Style Guide](design-style-guide.md)

______________________________________________________________________

## Document Structure - Pyramid

Each section is composed as needed. Recommended order: **Title -> Lead-in -> Diagram -> Table ->
Code** (omit if not applicable).

- Use ATX headings (`#`); do not use setext headings (`===`/`---`).
- Keep heading hierarchy intact; do not jump levels (H1 -> H3).

### File Encoding & Line Endings

- **Encoding**: UTF-8 (no BOM)
- **Line endings**: LF only

### Standard Section Template - Optional

```markdown
```

______________________________________________________________________

## Section Title

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Design Document Style Guide](design-style-guide.md)

> **Section Goal**: One sentence.

[Diagram or flowchart (optional)]

[Table explanation (optional)]

[Code example (optional)]

```text
## Optional code example
```

______________________________________________________________________

## Information Density

| Element       | Limit                                                  |
| ------------- | ------------------------------------------------------ |
| Table columns | \<= 5                                                  |
| List items    | \<= 7                                                  |
| Code lines    | \<= 100                                                |
| Node text     | \<= 18 characters; avoid line breaks in Mermaid labels |

______________________________________________________________________

## Document Naming and Series Labels

- Default document filenames use lowercase `kebab-case`.
- File names describe the stable subject. Status, freshness, owner, and review cadence belong in
  metadata, registry records, redirects, and stable-path contracts.
- Convention files may keep their tracked canonical names only when the surface requires them:
  [`README.md`](../../../README.md), [`CHANGELOG.md`](../../operations/release/CHANGELOG.md),
  `SKILL.md` within [`skills/`](../../../skills/), `CONTRIBUTING.md`,
  [`LICENSE`](../../../LICENSE), and repo-root [`AGENTS.md`](../../../AGENTS.md).
- Registered series prefixes are allowed only for tracked families:
  `adr`, `dec`, `aar`, `bp`, `co`, `eco`, `ir`. Treat these as catalog keys, not as a free-form
  naming habit.
- New series families require SSOT approval and registration in
  [`.config/tooling/repo/semantic_naming.toml`](../../../.config/tooling/repo/semantic_naming.toml)
  before use.
- Historical naming exceptions must stay exact and temporary. If the filename no longer carries the
  registered token or shell, remove the exception instead of keeping a dormant waiver.
- Do not encode unstable state or rhetorical claims in names (`current`, `latest`, `final`,
  `temp`, `full-picture`, `perfect-design`) unless the path is explicitly registered as
  compatibility debt.
- In headers and cross-references, prefer descriptive titles; use a file path or Doc ID when
  disambiguation is needed.
- Document Series metadata uses numeric parts: "Part 1/2", "Part 2/5" (no letters).
- Headings should be descriptive; avoid letter/number prefixes (A1, Q1, L0). Numeric-leading
  headings are acceptable only when the number is part of the meaning (for example, durations).
- Repo-wide naming conventions live in [Repo Layout and Artifact
  Policy](../reference/repo-layout.md).

______________________________________________________________________

## Doc Registry and Doc IDs

All SSOT documents are registered in [`docs/operations/registry-guide.md`](../../operations/registry-guide.md). Doc IDs are the only stable
identifiers; file names are organizational only.

Rules:

- Every active managed document under [`docs/README.md`](../../README.md) must appear in the registry.
- Doc ID format: `DOC-<DOMAIN>-NNN` (example: `DOC-CORE-001`).
- New documents must add a Doc ID entry and append it in the registry.
- Index files are views; prefer Doc IDs or a link to the registry.
- Never renumber Doc IDs; append new entries only.

Minimal metadata block for new docs (example):

```markdown
- **Doc ID**: DOC-CORE-999
- **Status**: Draft
- **Owner**: Architecture Committee
- **Reference map**: [Design Document Style Guide](design-style-guide.md)
```

Note: Use a relative link appropriate to the doc location; if the map is the doc itself, use
`Reference map: This document`. All SSOT docs must include a metadata block after the H1 with
Status, Last Updated/Date, and Reference map; this is enforced by [SSOT-26](../reference/runbook-registry.md).

______________________________________________________________________

## Mermaid Diagram Rules

- **Status**: Active
- **Last Updated**: 2026-03-03
- **Reference map**: [Design Document Style Guide](design-style-guide.md)

Baseline compatibility: Mermaid 9.1.7. Prefer minimal syntax and avoid renderer-specific features.
Approved diagram types are limited to the table below; newer types
(mindmap/timeline/quadrant/sankey) are not used in this repo.

______________________________________________________________________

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

- Prefer repo-level Mermaid config ([`.config/lint/markdown/mermaid.json`](../../../.config/lint/markdown/mermaid.json)) for consistent spacing and
  typography across docs. The repo default uses `flowchart.defaultRenderer = elk`.

Use the standard init line only when a diagram requires a local override.

```text
%%{init: {"theme": "base", "flowchart": {"nodeSpacing": 36, "rankSpacing": 44, "padding": 8, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontFamily": "Segoe UI, Arial, sans-serif", "fontSize": "12px", "lineColor": "#475569"}}}%%
```

Fast doc checks on changed files reject inline `theme: "neutral"` to prevent regressions; migrate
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

  It scopes to changed markdown files under [`docs/README.md`](../../README.md), [`examples/README.md`](../../../examples/README.md), and root [`README.md`](../../../README.md), then fails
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

______________________________________________________________________

## Table Rules

- **Status**: Active
- **Last Updated**: 2026-03-02
- **Reference map**: [Design Document Style Guide](design-style-guide.md)

______________________________________________________________________

## Intent

- Fidelity: headers map to stable concepts; avoid mixed semantics in a column.
- Clarity: one idea per column; keep tokens and units consistent.
- Elegance: compact phrasing, minimal filler, and clean alignment.

______________________________________________________________________

## Format

- Use backticks for code: `code`.
- Emphasis uses bold: **key point**.
- Columns 2-9; prefer 2-5. Split tables that exceed seven columns or 120 characters unless a
  matrix-style reference table needs 8-9 columns.
- Use a header row with noun-style labels; include units in headers when relevant.
- Keep column types consistent (text vs numeric vs status).
- Align numeric columns to the right (`---:`), text to the left (`---`), status to center (`:---:`).
- Use `Yes`/`No` and `N/A` consistently; avoid empty cells except intentional section dividers.
- Keep cells short (phrases, not sentences); move explanations to Notes or below the table.
- Avoid manual line breaks in cells; split the table if needed.
- Escape literal `|` as `\|` inside table cells.
- Keep column counts consistent; use empty cells for section dividers or split tables.

### Table Example

| Metric | Target (ms) | Notes        |
| ------ | ----------: | ------------ |
| P50    |          50 | steady-state |
| P99    |         250 | burst budget |

______________________________________________________________________

## Content Blocks

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Design Document Style Guide](design-style-guide.md)

______________________________________________________________________

## Lead-in

```markdown
> **Section Goal**: Explain the purpose.
```

### Tip

```markdown
> **Tip**: Important information.
```

### Warning

```markdown
> **Note**: Items that need attention.
```

______________________________________________________________________

## Code Blocks

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Design Document Style Guide](design-style-guide.md)

______________________________________________________________________

## Basic Rules

- Always specify a language: `python`, `typescript`, `java`.
- Add comments for key lines.
- Keep within 100 lines.
- Use 4 spaces for indentation.
- Python examples follow
  [Guidelines: Context + Rationale (Docs
  Mirror)](../../../rules/guidelines/context_rationale.md#code-standards).

### Code Example

```python
## Example: flat_map implementation for Effect
from typing import Callable, Generic, TypeVar

R = TypeVar("R")
S = TypeVar("S")


class Effect(Generic[R]):
    def __init__(self, fn: Callable[[], R]) -> None:
        self._fn = fn

    def flat_map(self, f: Callable[[R], "Effect[S]"]) -> "Effect[S]":
        """Compose Effect values."""
        return Effect(lambda: f(self._fn())._fn())
```

______________________________________________________________________

## ADR Document Standards

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Design Document Style Guide](design-style-guide.md)

______________________________________________________________________

## Standard Structure

Each ADR should contain the following sections (follow SSOT/MECE/DRY and avoid duplication):

| Section                 | Content                                                        | Requirement    |
| ----------------------- | -------------------------------------------------------------- | -------------- |
| Metadata                | Decision makers/priority/status/date/version/scope/constraints | Required       |
| Background              | Context + goals                                                | 2-3 paragraphs |
| Problem Statement       | Core problem + requirements + performance goals                | Required       |
| Constraints             | Compatibility/dependencies/standards/SSOT links                | Required       |
| Decision                | Chosen option + component mapping (SSOT)                       | Required       |
| Rationale               | Advantages/constraints comparison                              | Required       |
| Selection Guide         | Decision tree + step summary                                   | Recommended    |
| Architecture Boundaries | Boundary diagram + isolation mechanisms                        | Recommended    |
| Impact Assessment       | Benefits/risks/perf conclusion/acceptance                      | Required       |
| Compatibility Strategy  | Dual-path/degradation plan                                     | As needed      |
| Score                   | Model + deductions                                             | As needed      |
| Alternatives            | Why not chosen                                                 | Optional       |
| References              | Related ADRs/official links                                    | Required       |
| Notes                   | Prototypes/performance checks/proofs                           | Optional       |
| Version History         | 3-5 milestones (minor versions, newest first)                  | Required       |

Metadata blocks: Use bullet lists for consecutive metadata lines and include a Reference map line
(self or link to the data-platform overview). Do not use HTML line breaks (`<br>`) or trailing
backslashes to force line breaks. Keep a blank line before thematic breaks (`---`) to avoid
accidental setext headings in GitLab. Avoid manual line breaks inside tables, blockquotes, and
Mermaid labels.

### Title Rules

- **Length**: 8-32 characters, keep it short but descriptive.
- **Format**: `ADR-123: Noun Phrase` or `ADR-123: Verb + Noun`.
- **Bilingual**: Optional English subtitle in parentheses.

Examples:

- `ADR-003: Effect Standardization`
- `ADR-006: Constructor Injection`
- `ADR-001: Immutability (Immutability for Core)`
- Counterexample: `ADR-123: Detailed Plan for Designing the Effect Type System`

### Full Template

Use the complete ADR template: [ADR Template: [English Title]](../../adr/templates/adr-template.md)

The template includes:

- Metadata (decision makers/priority/status/date/version/scope/constraints)
- Background + Problem Statement
- Decision (options, component mapping, architecture boundaries)
- Rationale + Selection Guide
- Impact Assessment (benefits, risks, performance, acceptance)
- Compatibility Strategy + Score (optional)
- Alternatives + References + Version History

______________________________________________________________________

## Architecture Diagram Principles

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Design Document Style Guide](design-style-guide.md)

______________________________________________________________________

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
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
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

______________________________________________________________________

## Document Quality Checklist

- **Status**: Active
- **Last Updated**: 2026-03-02
- **Reference map**: [Design Document Style Guide](design-style-guide.md)

______________________________________________________________________

## Content Completeness

- [ ] Key sections have a lead-in or goal statement.
- [ ] Key concepts have diagrams or tables.
- [ ] Complex logic has code or pseudocode.
- [ ] Decision points and constraints are clear and traceable to SSOT.
- [ ] Reference map entry is present (domain map or parent doc for split sections).

### Visual Quality

- [ ] Mermaid diagrams avoid wasted whitespace.
- [ ] Table columns \<= 5 by default; 6-7 only when justified, and 8-9 reserved for matrix-style
  reference tables.
- [ ] No hard line breaks inside table cells.
- [ ] Metadata blocks use bullet lists; avoid `<br>`, trailing backslashes, and non-canonical
  thematic breaks (`---`).
- [ ] Code blocks have syntax highlighting.
- [ ] Clear hierarchy and scannability.

### Professionalism

- [ ] Terminology is consistent.
- [ ] No informal language or emoji.
- [ ] Logic is rigorous and consistent (MECE).
- [ ] No repeated information (DRY).
- [ ] Formatting is consistent.

______________________________________________________________________

## FAQ

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Design Document Style Guide](design-style-guide.md)

______________________________________________________________________

## How to Handle Complex Architecture?

**Approach**: Layered decomposition

- Overview diagram: show 3-5 core layers.
- Detail diagrams: expand each layer separately.

### Table Too Wide?

**Approach**: Split or transpose

- Split: multiple tables by topic.
- Transpose: swap rows and columns.

### Code Example Too Long?

**Approach**: Extract key logic

- Keep within 100 lines.
- Show only the core methods.
- Use comments for secondary code.
- Split into multiple examples or move to an appendix.

### Mermaid Errors

**Approach**: Reduce to minimal syntax, then add complexity

- Remove `%%{init}` or advanced syntax.
- Avoid `<` `>` in labels.
- Shorten node text; split nodes or use a legend; avoid label line breaks.
- Keep subgraph depth \<= 2.

### Mermaid Label Length Lint

**Purpose**: catch labels longer than 18 characters before review.

**Preferred check**: [SSOT-04](../reference/runbook-registry.md).

______________________________________________________________________

## Version History

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Design Document Style Guide](design-style-guide.md)

Rules:

- Use `YYYY-MM-DD` in the Date column.
- Order entries by date, newest first (reverse chronological).
- Record minor versions only (X.Y); roll fix/patch notes into the minor entry.
- Keep 3-5 milestone entries.

| Version | Date       | Notes                                                                                                                        |
| ------- | ---------- | ---------------------------------------------------------------------------------------------------------------------------- |
| 1.26    | 2026-03-27 | Relax matrix-style table lint to allow up to 9 columns while keeping 2-5 as the default and 8-9 as justified exceptions.     |
| 1.25    | 2026-03-02 | Strengthen table rules (2-7 columns, alignment, headers/units, and clarity) with tighter lint guidance.                      |
| 1.24    | 2026-02-08 | Require Status + Last Updated/Date in SSOT metadata blocks ([SSOT-26](../reference/runbook-registry.md))                     |
| 1.23    | 2026-02-08 | Require metadata blocks with Reference map ([SSOT-26](../reference/runbook-registry.md))                                     |
| 1.22    | 2026-02-08 | Add structure lint rules for heading hierarchy and table column consistency                                                  |
| 1.21    | 2026-02-08 | Expand thematic break guidance to `***` and `___`                                                                            |
| 1.20    | 2026-02-08 | Require blank line before thematic breaks to avoid setext headings                                                           |
| 1.19    | 2026-02-07 | Require Reference map entry in metadata blocks and checklist                                                                 |
| 1.18    | 2026-02-04 | Replace hard-break metadata blocks with bullet lists for GitLab rendering                                                    |
| 1.17    | 2026-02-04 | Replace HTML line breaks with Markdown hard breaks for GitLab rendering                                                      |
| 1.16    | 2026-02-03 | Enforce single-prefix naming (NN_TITLE) and reject duplicate folder prefixes                                                 |
| 1.15    | 2026-02-03 | Adopt series-folder + NN_TITLE naming; remove duplicate series prefixes                                                      |
| 1.14    | 2026-02-03 | Enforce NN_MM naming without series exceptions                                                                               |
| 1.13    | 2026-02-03 | Add REGISTRY and Doc ID rules                                                                                                |
| 1.12    | 2026-01-29 | Add Mermaid label length lint script                                                                                         |
| 1.11    | 2026-01-29 | Add Mermaid label length lint note                                                                                           |
| 1.10    | 2026-01-29 | Remove Mermaid label line breaks; prefer short labels and node splits                                                        |
| 1.9     | 2026-01-28 | Align five-layer architecture layout with ADR/core docs (use `flowchart LR`)                                                 |
| 1.8     | 2026-01-28 | Enforce hard line breaks for metadata blocks to avoid header/footer collapse                                                 |
| 1.7     | 2026-01-28 | Remove Mermaid label line breaks in diagrams and style guidance                                                              |
| 1.6     | 2026-01-26 | Align Effect wording with ctx + Result boundary                                                                              |
| 1.5     | 2026-01-26 | Mermaid selection matrix, swimlane layout, compact spacing rules; align Computation terminology with policy-wrapper boundary |
| 1.0     | 2026-01-22 | Initial version                                                                                                              |

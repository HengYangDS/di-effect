# Design Document Style Guide

- **Version**: 1.24
- **Last Updated**: 2026-02-08
- **Status**: Active
- **Reference map**: [data platform SSOT](../data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

> This guide aligns with [guidelines.md](../../../rules/guidelines.md). SSOT/MECE/DRY are the core principles.

______________________________________________________________________

## Table of Contents

| Section                                  | Link                                                                                 |
| ---------------------------------------- | ------------------------------------------------------------------------------------ |
| 1. Page Layout                           | [1. Page Layout](#1-page-layout)                                                     |
| 1.1 Document Structure (Pyramid)         | [1.1 Document Structure (Pyramid)](#11-document-structure---pyramid)                 |
| 1.2 Standard Section Template (Optional) | [1.2 Standard Section Template (Optional)](#12-standard-section-template---optional) |
| 1.3 Information Density                  | [1.3 Information Density](#13-information-density)                                   |
| 1.4 Document Naming and Series Labels    | [1.4 Document Naming and Series Labels](#14-document-naming-and-series-labels)       |
| 1.5 Doc Registry and Doc IDs             | [1.5 Doc Registry and Doc IDs](#15-doc-registry-and-doc-ids)                         |
| 2. Mermaid Diagram Rules                 | [2. Mermaid Diagram Rules](#2-mermaid-diagram-rules)                                 |
| 2.1 Diagram Types                        | [2.1 Diagram Types](#21-diagram-types---v917-approved)                               |
| 2.2 Color Palette (Soft Tones)           | [2.2 Color Palette (Soft Tones)](#22-color-palette---soft-tones)                     |
| 2.3 Flowchart Rules                      | [2.3 Flowchart Rules](#23-flowchart-rules)                                           |
| 2.4 Mermaid Example                      | [2.4 Mermaid Example](#24-mermaid-example)                                           |
| 3. Table Rules                           | [3. Table Rules](#3-table-rules)                                                     |
| 3.1 Format                               | [3.1 Format](#31-format)                                                             |
| 3.2 Table Example                        | [3.2 Table Example](#32-table-example)                                               |
| 4. Content Blocks                        | [4. Content Blocks](#4-content-blocks)                                               |
| 4.1 Lead-in                              | [4.1 Lead-in](#41-lead-in)                                                           |
| 4.2 Tip                                  | [4.2 Tip](#42-tip)                                                                   |
| 4.3 Warning                              | [4.3 Warning](#43-warning)                                                           |
| 5. Code Blocks                           | [5. Code Blocks](#5-code-blocks)                                                     |
| 5.1 Basic Rules                          | [5.1 Basic Rules](#51-basic-rules)                                                   |
| 5.2 Code Example                         | [5.2 Code Example](#52-code-example)                                                 |
| 6. ADR Document Standards                | [6. ADR Document Standards](#6-adr-document-standards)                               |
| 6.1 Standard Structure                   | [6.1 Standard Structure](#61-standard-structure)                                     |
| 6.2 Title Rules                          | [6.2 Title Rules](#62-title-rules)                                                   |
| 6.3 Full Template                        | [6.3 Full Template](#63-full-template)                                               |
| 7. Architecture Diagram Principles       | [7. Architecture Diagram Principles](#7-architecture-diagram-principles)             |
| 7.1 Layering                             | [7.1 Layering](#71-layering)                                                         |
| 7.2 Node Count                           | [7.2 Node Count](#72-node-count)                                                     |
| 7.3 Naming Rules                         | [7.3 Naming Rules](#73-naming-rules)                                                 |
| 7.4 Full Example                         | [7.4 Full Example](#74-full-example)                                                 |
| 8. Document Quality Checklist            | [8. Document Quality Checklist](#8-document-quality-checklist)                       |
| 8.1 Content Completeness                 | [8.1 Content Completeness](#81-content-completeness)                                 |
| 8.2 Visual Quality                       | [8.2 Visual Quality](#82-visual-quality)                                             |
| 8.3 Professionalism                      | [8.3 Professionalism](#83-professionalism)                                           |
| 9. FAQ                                   | [9. FAQ](#9-faq)                                                                     |
| 9.1 How to Handle Complex Architecture?  | [9.1 How to Handle Complex Architecture?](#91-how-to-handle-complex-architecture)    |
| 9.2 Table Too Wide?                      | [9.2 Table Too Wide?](#92-table-too-wide)                                            |
| 9.3 Code Example Too Long?               | [9.3 Code Example Too Long?](#93-code-example-too-long)                              |
| 9.4 Mermaid Errors                       | [9.4 Mermaid Errors](#94-mermaid-errors)                                             |
| 9.5 Mermaid Label Length Lint            | [9.5 Mermaid Label Length Lint](#95-mermaid-label-length-lint)                       |
| 10. Version History                      | [10. Version History](#10-version-history)                                           |

______________________________________________________________________

## 1. Page Layout

### 1.1 Document Structure - Pyramid

Each section is composed as needed. Recommended order: **Title -> Lead-in -> Diagram -> Table -> Code** (omit if not applicable).

- Use ATX headings (`#`); do not use setext headings (`===`/`---`).
- Keep heading hierarchy intact; do not jump levels (H1 -> H3).

### 1.1.1 File Encoding & Line Endings

- **Encoding**: UTF-8 (no BOM)
- **Line endings**: LF only

### 1.2 Standard Section Template - Optional

```markdown
## Section Title

> **Section Goal**: One sentence.

[Diagram or flowchart (optional)]

[Table explanation (optional)]

[Code example (optional)]
```

### 1.3 Information Density

| Element       | Limit                                                  |
| ------------- | ------------------------------------------------------ |
| Table columns | \<= 5                                                  |
| List items    | \<= 7                                                  |
| Code lines    | \<= 100                                                |
| Node text     | \<= 18 characters; avoid line breaks in Mermaid labels |

### 1.4 Document Naming and Series Labels

- Use numeric series labels: `01.01`, `01.02`, `02.01`, `02.02`, `03.01`... (no A/B/C).
- Series container lives in the **directory name** (domain folder or `NN_NAME` folder); file names use `NN_TITLE.md` (single numeric prefix).
- Avoid double numeric prefixes in file names (no `01_01_...` or `04_CONNECTORS/04_01_...`).
- Allowed exceptions: `README.md`, `ADR_TEMPLATE.md`, `REGISTRY.md`.
- In headers and cross-references, prefer the numeric label (e.g., "02.01") plus the file path.
- Document Series metadata uses numeric parts: "Part 1/2", "Part 2/5" (no letters).

### 1.5 Doc Registry and Doc IDs

All SSOT documents are registered in `docs/ssot/REGISTRY.md`. Doc IDs are
the only stable identifiers; file names are organizational only.

Rules:

- Every document under `docs/ssot` must appear in the registry.
- Doc ID format: `DOC-<DOMAIN>-NNN` (example: `DOC-CORE-001`).
- New documents must add a Doc ID entry and append it in the registry.
- Index files are views; prefer Doc IDs or a link to the registry.
- Never renumber Doc IDs; append new entries only.

Minimal metadata block for new docs (example):

```markdown
- **Doc ID**: DOC-CORE-999
- **Status**: Draft
- **Owner**: Architecture Committee
- **Reference map**: [data platform SSOT](../data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)
```

Note: Use a relative link appropriate to the doc location; if the map is the doc itself, use `Reference map: This document`.
All SSOT docs must include a metadata block after the H1 with Status, Last Updated/Date, and Reference map; this is enforced by SSOT-26.

______________________________________________________________________

## 2. Mermaid Diagram Rules

Baseline compatibility: Mermaid 9.1.7. Prefer minimal syntax and avoid renderer-specific features.
Approved diagram types are limited to the table below; newer types (mindmap/timeline/quadrant/sankey) are not used in this repo.

### 2.1 Diagram Types - v9.1.7 Approved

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

### 2.2 Color Palette - Soft Tones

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
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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

### 2.3 Flowchart Rules

- Use the standard init line for consistent spacing:
  `%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%`
- Architecture boundary diagrams use **swimlane layout**: `flowchart LR` + subgraph `direction TB`.
- Subgraph labels \<= 12 characters; if longer, shorten to one word.
- Connect **nodes across lanes**, avoid linking subgraph IDs.
- Subgraph nesting depth \<= 2.
- Node IDs in English, display text in `["]`.
- Avoid `<` or `>` in labels; use words like "less than" or "greater than".

Avoid HTML line breaks in Mermaid labels. Keep labels single-line; shorten, split nodes, or add a legend if needed.

**Continued**:

- Keep labels short (\<= 18 chars). If text crowds edges, simplify or adjust spacing by +4 to +8 (`nodeSpacing`, `rankSpacing`).
- Keep edge labels short.

### 2.4 Mermaid Example

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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

## 3. Table Rules

### 3.1 Format

- Use backticks for code: `code`.
- Emphasis uses bold: **key point**.
- Columns 2-5.
- Avoid manual line breaks in cells; split the table if needed.
- Escape literal `|` as `\|` inside table cells.
- Keep column counts consistent; use empty cells for section dividers or split tables.

### 3.2 Table Example

| Component              | Responsibility          | Notes                 |
| ---------------------- | ----------------------- | --------------------- |
| `Effect[R, E, T]`      | Composition abstraction | ctx + Result          |
| `Computation[R, E, T]` | Policy wrapper          | Metadata/policy/hooks |
| `Injector`             | Dependency resolution   | Lifecycle             |

______________________________________________________________________

## 4. Content Blocks

### 4.1 Lead-in

```markdown
> **Section Goal**: Explain the purpose.
```

### 4.2 Tip

```markdown
> **Tip**: Important information.
```

### 4.3 Warning

```markdown
> **Note**: Items that need attention.
```

______________________________________________________________________

## 5. Code Blocks

### 5.1 Basic Rules

- Always specify a language: `python`, `typescript`, `java`.
- Add comments for key lines.
- Keep within 100 lines.
- Use 4 spaces for indentation.
- Python examples follow [guidelines.md](../../../rules/guidelines.md).

### 5.2 Code Example

```python
# Example: flat_map implementation for Effect
from typing import Callable, Generic, TypeVar

R = TypeVar('R')
S = TypeVar('S')

class Effect(Generic[R]):
    def __init__(self, fn: Callable[[], R]) -> None:
        self._fn = fn

    def flat_map(self, f: Callable[[R], 'Effect[S]']) -> 'Effect[S]':
        """Compose Effect values."""
        return Effect(lambda: f(self._fn())._fn())
```

______________________________________________________________________

## 6. ADR Document Standards

### 6.1 Standard Structure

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

Metadata blocks: Use bullet lists for consecutive metadata lines and include a Reference map line (self or link to the data-platform overview). Do not use HTML line breaks (`<br>`) or trailing backslashes to force line breaks. Keep a blank line before thematic breaks (mdformat underscore line) to avoid accidental setext headings in GitLab. Avoid manual line breaks inside tables, blockquotes, and Mermaid labels.

### 6.2 Title Rules

- **Length**: 8-32 characters, keep it short but descriptive.
- **Format**: `ADR-XXX: Noun Phrase` or `ADR-XXX: Verb + Noun`.
- **Bilingual**: Optional English subtitle in parentheses.

Examples:

- `ADR-003: Effect Standardization`
- `ADR-006: Constructor Injection`
- `ADR-001: Immutability (Immutability for Core)`
- Counterexample: `ADR-XXX: Detailed Plan for Designing the Effect Type System`

### 6.3 Full Template

Use the complete ADR template: [ADR_TEMPLATE.md](../../adr/ADR_TEMPLATE.md)

The template includes:

- Metadata (decision makers/priority/status/date/version/scope/constraints)
- Background + Problem Statement
- Decision (options, component mapping, architecture boundaries)
- Rationale + Selection Guide
- Impact Assessment (benefits, risks, performance, acceptance)
- Compatibility Strategy + Score (optional)
- Alternatives + References + Version History

______________________________________________________________________

## 7. Architecture Diagram Principles

### 7.1 Layering

- **Swimlane layout** (`flowchart LR` + subgraph `TB`): architecture boundaries (Core/Boundary/User).
- **Horizontal layout** (`flowchart LR`): data flow and pipelines.
- **Five-layer architecture** (Result -> Injector): use **horizontal layout** (`flowchart LR`) to show execution flow.
- **Vertical layout** (`flowchart TB`): hierarchy and call stack.

### 7.2 Node Count

| Diagram Type | Nodes | Reason                    |
| ------------ | ----- | ------------------------- |
| Overview     | 3-5   | Highlight core concepts   |
| Detail       | 6-12  | Show full flow            |
| Interaction  | 2-4   | Focus on key interactions |

### 7.3 Naming Rules

- **Node names**: noun phrases, 2-3 words.
- **Edge labels**: verbs or prepositions, 1-2 words.
- **Avoid**: `<` `>` comparison symbols, long sentences, implementation details.

### 7.4 Full Example

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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

## 8. Document Quality Checklist

### 8.1 Content Completeness

- [ ] Key sections have a lead-in or goal statement.
- [ ] Key concepts have diagrams or tables.
- [ ] Complex logic has code or pseudocode.
- [ ] Decision points and constraints are clear and traceable to SSOT.
- [ ] Reference map entry is present (self or link to data-platform overview).

### 8.2 Visual Quality

- [ ] Mermaid diagrams avoid wasted whitespace.
- [ ] Table columns \<= 5.
- [ ] No hard line breaks inside table cells.
- [ ] Metadata blocks use bullet lists; avoid `<br>`, trailing backslashes, and non-canonical thematic breaks (mdformat underscore line).
- [ ] Code blocks have syntax highlighting.
- [ ] Clear hierarchy and scannability.

### 8.3 Professionalism

- [ ] Terminology is consistent.
- [ ] No informal language or emoji.
- [ ] Logic is rigorous and consistent (MECE).
- [ ] No repeated information (DRY).
- [ ] Formatting is consistent.

______________________________________________________________________

## 9. FAQ

### 9.1 How to Handle Complex Architecture?

**Approach**: Layered decomposition

- Overview diagram: show 3-5 core layers.
- Detail diagrams: expand each layer separately.

### 9.2 Table Too Wide?

**Approach**: Split or transpose

- Split: multiple tables by topic.
- Transpose: swap rows and columns.

### 9.3 Code Example Too Long?

**Approach**: Extract key logic

- Keep within 100 lines.
- Show only the core methods.
- Use comments for secondary code.
- Split into multiple examples or move to an appendix.

### 9.4 Mermaid Errors

**Approach**: Reduce to minimal syntax, then add complexity

- Remove `%%{init}` or advanced syntax.
- Avoid `<` `>` in labels.
- Shorten node text; split nodes or use a legend; avoid label line breaks.
- Keep subgraph depth \<= 2.

### 9.5 Mermaid Label Length Lint

**Purpose**: catch labels longer than 18 characters before review.

**Preferred check**: SSOT-04 in [05_RUNBOOK_REGISTRY.md](../reference/05_RUNBOOK_REGISTRY.md).

______________________________________________________________________

## 10. Version History

Rules:

- Use `YYYY-MM-DD` in the Date column.
- Order entries by date, newest first (reverse chronological).
- Record minor versions only (X.Y); roll fix/patch notes into the minor entry.
- Keep 3-5 milestone entries.

| Version | Date       | Notes                                                                                                                        |
| ------- | ---------- | ---------------------------------------------------------------------------------------------------------------------------- |
| 1.24    | 2026-02-08 | Require Status + Last Updated/Date in SSOT metadata blocks (SSOT-26)                                                         |
| 1.23    | 2026-02-08 | Require metadata blocks with Reference map (SSOT-26)                                                                         |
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

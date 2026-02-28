# 6. ADR Document Standards

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../01_DESIGN_STYLE_GUIDE.md](../01_DESIGN_STYLE_GUIDE.md)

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

Metadata blocks: Use bullet lists for consecutive metadata lines and include a Reference map line
(self or link to the data-platform overview). Do not use HTML line breaks (`<br>`) or trailing
backslashes to force line breaks. Keep a blank line before thematic breaks (`---`) to avoid
accidental setext headings in GitLab. Avoid manual line breaks inside tables, blockquotes, and
Mermaid labels.

### 6.2 Title Rules

- **Length**: 8-32 characters, keep it short but descriptive.
- **Format**: `ADR-123: Noun Phrase` or `ADR-123: Verb + Noun`.
- **Bilingual**: Optional English subtitle in parentheses.

Examples:

- `ADR-003: Effect Standardization`
- `ADR-006: Constructor Injection`
- `ADR-001: Immutability (Immutability for Core)`
- Counterexample: `ADR-123: Detailed Plan for Designing the Effect Type System`

### 6.3 Full Template

Use the complete ADR template: [ADR_TEMPLATE.md](../../adr/templates/ADR_TEMPLATE.md)

The template includes:

- Metadata (decision makers/priority/status/date/version/scope/constraints)
- Background + Problem Statement
- Decision (options, component mapping, architecture boundaries)
- Rationale + Selection Guide
- Impact Assessment (benefits, risks, performance, acceptance)
- Compatibility Strategy + Score (optional)
- Alternatives + References + Version History

---

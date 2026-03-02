# Version History

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Design Document Style Guide](../01_DESIGN_STYLE_GUIDE.md)

Rules:

- Use `YYYY-MM-DD` in the Date column.
- Order entries by date, newest first (reverse chronological).
- Record minor versions only (X.Y); roll fix/patch notes into the minor entry.
- Keep 3-5 milestone entries.

| Version | Date       | Notes                                                                                                                        |
| ------- | ---------- | ---------------------------------------------------------------------------------------------------------------------------- |
| 1.25    | 2026-03-02 | Strengthen table rules (2-7 columns, alignment, headers/units, and clarity) with tighter lint guidance.                      |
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

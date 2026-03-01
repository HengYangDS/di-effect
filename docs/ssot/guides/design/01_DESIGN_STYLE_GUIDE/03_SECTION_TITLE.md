# Section Title

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Design Document Style Guide](../01_DESIGN_STYLE_GUIDE.md)

> **Section Goal**: One sentence.

[Diagram or flowchart (optional)]

[Table explanation (optional)]

[Code example (optional)]

```text
# Optional code example
```

---

## Information Density

| Element       | Limit                                                  |
| ------------- | ------------------------------------------------------ |
| Table columns | \<= 5                                                  |
| List items    | \<= 7                                                  |
| Code lines    | \<= 100                                                |
| Node text     | \<= 18 characters; avoid line breaks in Mermaid labels |

---

## Document Naming and Series Labels

- Use numeric series labels: `01.01`, `01.02`, `02.01`, `02.02`, `03.01`... (no A/B/C).
- Series container lives in the **directory name** (domain folder or `NN_NAME` folder); file names
  use `NN_TITLE.md` (single numeric prefix).
- Split section files may use `NN_X_TITLE.md` to preserve ordering; keep `X` to a single digit and
  avoid deeper numeric stacking.
- Avoid double numeric prefixes in file names (no `01_01_...` or `04_CONNECTORS/04_01_...`).
- Allowed exceptions: `README.md`, `ADR_TEMPLATE.md`, `REGISTRY.md`.
- In headers and cross-references, prefer the numeric label (e.g., "02.01") plus the file path.
- Document Series metadata uses numeric parts: "Part 1/2", "Part 2/5" (no letters).
- Headings should be descriptive; avoid letter/number prefixes (A1, Q1, L0) unless required for
  series numbering.
- Repo-wide naming conventions live in [Repo Layout and Artifact Policy](../../reference/06_REPO_LAYOUT.md).

---

## Doc Registry and Doc IDs

All SSOT documents are registered in `docs/ssot/REGISTRY.md`. Doc IDs are the only stable
identifiers; file names are organizational only.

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
- **Reference map**: [01_DESIGN_STYLE_GUIDE.md](../01_DESIGN_STYLE_GUIDE.md)
```

Note: Use a relative link appropriate to the doc location; if the map is the doc itself, use
`Reference map: This document`. All SSOT docs must include a metadata block after the H1 with
Status, Last Updated/Date, and Reference map; this is enforced by SSOT-26.

# Table Rules

- **Status**: Active
- **Last Updated**: 2026-03-02
- **Reference map**: [Design Document Style Guide](../01_DESIGN_STYLE_GUIDE.md)

---

## Intent

- Fidelity: headers map to stable concepts; avoid mixed semantics in a column.
- Clarity: one idea per column; keep tokens and units consistent.
- Elegance: compact phrasing, minimal filler, and clean alignment.

---

## Format

- Use backticks for code: `code`.
- Emphasis uses bold: **key point**.
- Columns 2-7; prefer 2-5. Split tables that exceed five columns or 120 characters.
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

# 3. Table Rules

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../01_DESIGN_STYLE_GUIDE.md](../01_DESIGN_STYLE_GUIDE.md)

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

---

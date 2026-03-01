# Table Rules

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Design Document Style Guide](../01_DESIGN_STYLE_GUIDE.md)

## Format

- Use backticks for code: `code`.
- Emphasis uses bold: **key point**.
- Columns 2-5.
- Avoid manual line breaks in cells; split the table if needed.
- Escape literal `|` as `\|` inside table cells.
- Keep column counts consistent; use empty cells for section dividers or split tables.

### Table Example

| Component              | Responsibility          | Notes                 |
| ---------------------- | ----------------------- | --------------------- |
| `Effect[R, E, T]`      | Composition abstraction | ctx + Result          |
| `Computation[R, E, T]` | Policy wrapper          | Metadata/policy/hooks |
| `Injector`             | Dependency resolution   | Lifecycle             |

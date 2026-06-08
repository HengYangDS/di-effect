# Design: OpenSpec Stable Anchor Diagnostics

---

## Context

`spec-topology` already parses live requirement and scenario headings through one validation owner.
The same owner can derive normalized anchor keys without introducing a second Markdown parser.

---

## Decisions

### Normalize headings conservatively

The anchor key lowercases text, replaces non-alphanumeric runs with one dash, and trims dash
boundaries. This mirrors the collision class maintainers care about without binding the repository
to one renderer-specific slug algorithm.

### Keep collision scope aligned with ownership

Requirement anchor collisions are checked within each capability because requirement ownership is
capability-local. Scenario anchor collisions are checked within each capability and across
capabilities because scenario titles are common review and delta anchors.

### Report collisions without mutating specs

The validation helper emits typed topology findings. The CLI only reports them; accepted remediation
still happens through a normal OpenSpec change.

---

## Consequences

- Maintainers get an executable signal before a heading rename or punctuation-only edit creates an
  ambiguous anchor.
- The topology gate remains a single command instead of adding a parallel stable-anchor command.

# Guidelines Content

This directory contains the split guideline content referenced by
[rules/guidelines.md](../guidelines.md).

---

## How To Use

- Start at the entry point: [rules/guidelines.md](../guidelines.md).
- Use [quick_reference.md](quick_reference.md) for the checklist.
- Use the layer files for depth:

  - [decision_lookup.md](decision_lookup.md)
  - [implementation_reference.md](implementation_reference.md)
  - [context_rationale.md](context_rationale.md)
  - [advanced_topics.md](advanced_topics.md)
  - [quality_assurance.md](quality_assurance.md)

- Use appendices when you need tables or examples: [appendices/README.md](appendices/README.md).
- Document metadata lives in [metadata.md](metadata.md).
- Generate an offline bundle with `python -m scripts.maintenance.generate_guidelines_bundle`.

---

## Extension Rules

- Add new content under this folder and link it from [rules/guidelines.md](../guidelines.md).
- Prefer appendices for volatile or table-heavy content.

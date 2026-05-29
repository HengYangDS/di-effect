# Design: CI Mdformat Push Closure

---

## Approach

Use the repository Markdown formatter on the single archived proposal identified by full pre-push
policy. Do not add migration code, alias paths, policy exceptions, or new validation layers.

The verification boundary is intentionally narrow:

- docs fast check for the formatted archived proposal and this change's Markdown files;
- OpenSpec strict validation for this lifecycle record;
- changed-scope policy to confirm the docs-only closeout is clean before commit.

---

## Non-Goals

- No CI template changes.
- No live spec deltas.
- No new skill, scanner, proof, or rules surface.

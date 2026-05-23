# Design: Hosted Mermaid Browser Bootstrap Gate

---

## Boundary

The gate belongs in the hosted CI template because the cost comes from runner bootstrap before the
repository policy graph can short-circuit cached proof steps. The Mermaid checker remains unchanged;
the template only decides whether the browser runtime must be prepared up front.

## Predicate

Install the browser when any of these conditions holds:

- the lane is not the fast changed-scope mode
- base/head cannot be resolved
- CI bootstrap files, Mermaid config, Mermaid runtime code, or policy docs-preflight code changed
- a changed Markdown file contains a Mermaid code fence
- diff resolution fails

Skip the browser only when the fast changed scope proves none of those are true.

## Invariants

- The gate is fail-closed for broad or uncertain scopes.
- Generated `.gitlab-ci.yml` stays synchronized with the tracked template.
- The skip is visible in job logs.

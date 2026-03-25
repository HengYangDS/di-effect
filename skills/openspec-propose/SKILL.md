---
name: openspec-propose
description: Create and scaffold an OpenSpec change through the official CLI and resolved artifact instructions. Use when a user wants to start a change, capture scope, or generate proposal, specs, design, and tasks in dependency order.
---

# OpenSpec Propose

Use the official OpenSpec CLI as the source of truth for artifact order, dependency
resolution, and schema-specific instructions.

## Workflow

1. Resolve the change slug.
1. If the user already gave a clear kebab-case slug, use it.
1. Otherwise derive one from the requested feature, fix, or refactor and confirm when ambiguity matters.
1. Create the change with `openspec new change <slug>`.
1. Read `openspec status --change <slug> --json` to discover the active schema,
   artifact dependency graph, and `applyRequires` contract.
1. Generate artifacts in dependency order.
1. For each artifact that is ready, run
   `openspec instructions <artifact> --change <slug> --json`.
1. Read completed dependency artifacts before writing the next artifact.
1. Treat `context`, `rules`, and `instruction` as constraints for your authoring,
   not text to paste into the output file.
1. Use the resolved `template` and `outputPath` to create the artifact.
1. Continue until every artifact required by `applyRequires` is complete.
1. Re-run `openspec status --change <slug> --json` after each artifact batch so
   the workflow follows the schema rather than hard-coded assumptions.

## Guardrails

- Prefer the official artifact graph over repository folklore.
- If the repository adds local policy checks, run them after the official artifact
  generation flow instead of replacing the flow.
- If critical product context is missing, ask once and continue.
- Do not start implementation code while acting in propose mode.
- Leave the change apply-ready: proposal, delta specs, design when required, and
  tasks must match the active schema and repository policy.

# Tasks: Stabilize tracked generated doc metadata and lifecycle routing

______________________________________________________________________

## Status

- State: archived
- Progress: 11/11 completed
- Last Updated: 2026-03-31

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Route the work through the existing `document-lifecycle` capability instead of inventing
  a new docs-governance capability.
- [x] 0.2 Confirm the lifecycle guide should split on the compilation-versus-runtime boundary
  rather than by a mechanical line cap.

______________________________________________________________________

## Implementation

- [x] 1.1 Remove render-time timestamps and dates from tracked generated Markdown views, stop drift
  checks from normalizing those volatile lines away, and align doc freshness policy so generated
  views are not forced back onto authored-doc metadata rules.
- [x] 1.2 Remove checkout-`HEAD` emission from `status_metrics` so tracked auto blocks only store
  commit-stable retained report identity.
- [x] 1.3 Split the lifecycle architecture guide into a runtime companion doc and refresh routing,
  registry, and appendix surfaces together.
- [x] 1.4 Register the RepoOS summary as a governed root-domain generated view, make the root domain
  explicit in taxonomy, and front-load RepoOS/DocOS generated-artifact drift checks into policy and
  fast doc checks.
- [x] 1.5 Align tracked DocOS JSON rendering with the repository's canonical JSON formatting so
  pre-commit normalization cannot reintroduce generated artifact drift after checks pass.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted generator/renderer and `update_doc_auto_blocks` unit tests plus `ruff` on
  the changed script, package, and test surfaces.
- [x] 2.2 Run `python -m scripts.run.run_doc_checks_fast` and
  `python -m scripts.checks.check_ssot_metadata --all --warn-only`.
- [x] 2.3 Run `python -m scripts.generate.generate_repo_ontology_view --check`,
  `python -m scripts.docs.generate_docos_artifacts --check`,
  `python -m scripts.checks.check_spec_deltas`, and `openspec validate --changes`.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after merge and synchronize any promoted live specs.

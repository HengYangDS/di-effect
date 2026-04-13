# Design: Harden OpenSpec Taxonomy Governance

______________________________________________________________________

## Context

The repository already says that live requirements route first to a sub-capability and
then to a parent capability, but the enforcement stops early. `proposal.md` requires
`primary invariant=` and `via=`, yet the current checks only verify that those fields
exist; they do not verify that `via=` resolves to a live routing registry, that live
sub-capabilities are globally unique, or that boundary docs remain structurally complete.

The repository also already has the right repo-local extension surface: each live
capability may carry `design.md` as a non-normative boundary map. The correct move is to
eat that existing capability fully and validate it, not to introduce a parallel taxonomy
file beside the official OpenSpec structure.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Make live capability `design.md` files the machine-checked routing registry for repo-local taxonomy rules.
- Ensure active proposal `via=` labels resolve to the current live registry for modified capabilities.
- Fail validation when sub-capability ownership is duplicated across live capabilities.
- Improve authoring guidance so changes split by primary invariant instead of collapsing unrelated work.

**Non-Goals:**

- Creating a new top-level capability in this change.
- Adding custom `active/` or `archive/` semantics under `openspec/specs/`.
- Replacing official OpenSpec CLI validation or archive behavior with a repo-defined lifecycle.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec status --change <slug> --json`
  - `openspec instructions <artifact> --change <slug> --json`
  - `openspec validate`
  - `openspec archive <slug>`

- Repo-local extensions retained:

  - live capability `design.md` boundary docs under `openspec/specs/<capability>/`
  - `check_openspec_change_completeness.py`
  - `check_spec_deltas.py`

- Rejected parallel workflow:

  - a dedicated `taxonomy.yaml` or other standalone registry file, because it would duplicate truth already present in live capability boundary docs and create another drift surface

______________________________________________________________________

## Decisions

- Treat each live `openspec/specs/<capability>/design.md` file as the checked routing registry for repo-local taxonomy rules.
- Extend `check_spec_deltas.py` to require the existing boundary-doc sections and to enforce global uniqueness of declared sub-capability names.
- Extend `check_openspec_change_completeness.py` so modified capability `via=` metadata must resolve to the live registry in the corresponding boundary doc.
- Update `openspec/specs/README.md`, schema templates, and config guidance so future authors split work by primary invariant and understand that `design.md` is the repo-local routing registry.
- Keep the current top-level capability set unchanged because the existing split scorecard is not met for another top-level split today.

______________________________________________________________________

## Risks / Trade-offs

- Markdown-table parsing is more brittle than a custom data file: mitigate by limiting parsing to one constrained registry table format that already exists in live boundary docs.
- Stronger validation can surface existing drift immediately: mitigate by updating the live docs and tests in the same change.
- Authoring guidance becomes stricter: mitigate by baking the rules into templates and validator error messages instead of relying on tribal knowledge.

______________________________________________________________________

## Migration Plan

- Update live governance and quality requirements plus the shared specs README.
- Strengthen boundary-doc guidance for taxonomy ownership and change splitting.
- Extend the two existing validation scripts and tests.
- Validate the updated change flow and close out through the normal archive path.

______________________________________________________________________

## Open Questions

- None.

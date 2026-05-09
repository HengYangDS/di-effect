# Design: extract-python-ast-pattern-issue-kernel

---

## Context

The remaining compactable hotspot in `check_mapping_helper_usage.py` was the generic-helper shell.
It repeated the same AST traversal style across multiple local rules:

- import-from symbol checks
- module-alias attribute call checks
- single-hop private-wrapper forwarding checks

The policy differences were just rule rows. The traversal mechanics were duplicated.

---

## Goals / Non-Goals

**Goals:**

- Add one narrow shared helper for ordered AST issue-pattern matching.
- Preserve generic-helper issue wording, rule sequence, and checker entrypoint.
- Keep policy tables local to the checker instead of hiding them behind a framework.
- Add focused tests for helper behavior and ordering.

**Non-Goals:**

- Convert proof rules into a declarative DSL.
- Rework boundary-parse, text-IO, or JSON/TOML writer slices again in the same batch.
- Broaden the helper to filesystem or policy loading concerns.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`, `openspec instructions`, and `openspec validate`
  - live capability ownership under `openspec/specs/proof-lane-execution/`

- Repo-local extensions retained:

  - `di_effect_tooling.repo.python_ast_*` remains the repository-owned family for proof-runtime AST
    helpers
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
    ```

    remains the stable rule host and CLI surface

- Rejected parallel workflow:

  - CEL, CUE, OPA/Rego, or another DSL were rejected because the remaining residue is just ordered
    AST pattern matching; another language would add ontology without reducing the live proof
    surface

---

## Decisions

- Add `di_effect_tooling.repo.python_ast_patterns` with three rule kinds: `ImportFromIssueRule`,
  `AttributeCallIssueRule`, and `PrivateCallWrapperIssueRule`.
- Preserve issue ordering by executing the declared rule list in order instead of trying to merge
  everything into one source-order visitor.
- Keep helper-name resolution for canonical private writer wrappers local to
  `check_mapping_helper_usage.py` because that logic is policy-specific.
- Keep the new helper pure-AST and issue-string oriented; no filesystem, policy loading, or CLI
  logic moves into it.
- Rollback stays simple: the rule list can be expanded back into inline helper loops without any
  public interface change.

---

## Risks / Trade-offs

- Over-generalizing the helper could obscure local rule intent. Mitigation: keep only the traversal
  mechanics shared and leave issue labels plus rule rows local.
- A single-pass visitor could have changed issue ordering. Mitigation: keep explicit ordered rule
  evaluation, which matches current proof expectations.
- The new helper could become a grab-bag for unrelated AST logic. Mitigation: limit it to
  import/call/wrapper issue patterns and keep other concerns in their existing `python_ast_*`
  modules.

---

## Migration Plan

- Add `python_ast_patterns.py` with ordered AST issue-pattern helpers.
- Rebase `_collect_generic_helper_issues` onto one ordered rule list.
- Add focused tests for pattern ordering and wrapper detection.
- Run focused `ruff`, focused `pytest`, `openspec validate --changes`, and scoped
  `git diff --check`.

---

## Open Questions

- None for this slice; the next remaining checker hotspot is whatever generic-helper policy residue
  still remains after this ordered pattern extraction stabilizes.

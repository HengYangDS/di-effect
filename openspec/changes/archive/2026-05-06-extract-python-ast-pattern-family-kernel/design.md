# Design: extract-python-ast-pattern-family-kernel

---

## Context

The earlier pattern-kernel slice extracted raw AST traversal for import, attribute-call, and
single-hop private-wrapper matching. The next residue was one layer higher:

- one policy row often expands into two adjacent rules
- one single-hop wrapper resolver often accepts either a direct imported alias or a
  `module_alias.helper(...)` call and returns the canonical helper name

Those are still mechanics. The policy choices remain:

- which rows exist
- which paths are allowed
- what issue wording each row emits

---

## Goals / Non-Goals

**Goals:**

- Extend the shared pattern helper just enough to remove repeated family mechanics.
- Keep generic-helper policy rows visible and local to the checker.
- Preserve exact issue wording and rule order.

**Non-Goals:**

- Turn the checker into a declarative DSL or move policy into config.
- Generalize beyond import-plus-attribute pairs and direct-or-attribute helper-name resolution.
- Rework unrelated AST collectors in the same batch.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`, `openspec instructions`, and `openspec validate`
  - live capability ownership under `openspec/specs/proof-lane-execution/`

- Repo-local extensions retained:

  - `di_effect_tooling.repo.python_ast_patterns` remains the repository-owned host for ordered AST
    issue-pattern mechanics
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
    ```

    remains the stable proof entrypoint and local policy host

- Rejected parallel workflow:

  - CEL, CUE, OPA/Rego, or another DSL remain rejected because this slice only removes repeated
    pattern-family mechanics; another language would add ontology without shrinking the proof lane

---

## Decisions

- Add `ImportAttributeIssueSpec` plus `build_import_attribute_issue_rules(...)` to expand one local
  policy row into ordered import and attribute-call rules.
- Add `bind_direct_or_attribute_helper_name_resolver(...)` so single-hop private-wrapper checks can
  reuse one bound canonical-helper resolver instead of hand-writing direct-name and module-attribute
  branches in the checker.
- Keep the wildcard-import rule and issue-label text local to `check_mapping_helper_usage.py`.
- Keep generic-helper allowlist filtering local by deriving policy specs per parsed module before
  handing them to the shared pattern family helper.
- Rollback remains localized: the checker can inline the rule-family expansion and helper-name
  resolution again without changing public behavior.

---

## Risks / Trade-offs

- Over-generalizing rule families could hide policy meaning. Mitigation: keep only the
  pair-expansion mechanics shared and leave row content local.
- Helper-name resolution could accidentally accept foreign attribute calls. Mitigation: require both
  allowed attribute names and bound module aliases.
- Additional helper types could make `python_ast_patterns.py` too broad. Mitigation: keep scope
  limited to AST issue-pattern mechanics and avoid filesystem/policy logic.

---

## Migration Plan

- Extend `python_ast_patterns.py` with the new family helpers.
- Rebase generic-helper rule construction onto the shared helpers.
- Add focused pattern-helper tests and rerun checker coverage.
- Run focused `ruff`, focused `pytest`, `openspec validate --changes`, and scoped
  `git diff --check`.

---

## Open Questions

- None for this slice; after it lands, the next remaining hotspot is the still-local generic-helper
  collection shell itself or other configuration residue around the checker entrypoint.

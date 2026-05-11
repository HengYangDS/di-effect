# Design: extract-python-ast-pattern-collector-kernel

---

## Context

`python_ast_collectors.py` already owns governed visitor-builder and boundary-parse runtimes, but
pattern-based proof lanes still had one smaller orchestration shell left in the checker:

- per-module pattern rule construction
- immediate dispatch into `collect_pattern_issues(...)`
- governed-root filtering around that dispatch

That runtime is structural, not policy. It belongs with the other shared collector helpers.

---

## Goals / Non-Goals

**Goals:**

- Add one narrow shared runtime for governed pattern-rule dispatch.
- Preserve local rule builders, issue text, and collector ordering.
- Keep `check_mapping_helper_usage.py` as the stable proof entrypoint.

**Non-Goals:**

- Create another abstraction over policy rows or pattern semantics.
- Rework visitor collectors or boundary-parse logic again in this same slice.
- Introduce a DSL or external rules framework.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`, `openspec instructions`, and `openspec validate`
  - live capability ownership under `openspec/specs/proof-lane-execution/`

- Repo-local extensions retained:

  - `di_effect_tooling.repo.python_ast_collectors` remains the repository-owned host for governed
    AST collector orchestration
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
    ```

    remains the stable proof entrypoint and local rule host

- Rejected parallel workflow:

  - CEL, CUE, OPA/Rego, or another DSL remain rejected because this slice only extracts the
    pattern-collector runtime bridge; another language would add ontology without shrinking the
    proof lane

---

## Decisions

- Add `collect_pattern_rule_issues(...)` to `python_ast_collectors.py` as the pattern analogue of
  `collect_visitor_issues(...)`.
- Keep per-module rule construction local via a `rule_builder(module)` callback instead of moving
  generic-helper policy rows into the shared runtime.
- Reuse existing governed-root and allowlist handling from `collect_governed_python_issues(...)`.
- Keep extensionless githook coverage explicit through the runtime parameters rather than assuming a
  checker-specific default inside the helper.
- Rollback remains localized: the checker can inline the pattern dispatch wrapper again without any
  public interface change.

---

## Risks / Trade-offs

- Another small helper could over-fragment the collector runtime. Mitigation: this helper is the
  exact pattern analogue of an already-retained visitor runtime.
- Pattern-rule builders could become too generic. Mitigation: the helper only orchestrates dispatch;
  all rule construction remains local.
- Shared governed filtering could accidentally alter hook coverage. Mitigation: keep
  `include_extensionless_roots` explicit and cover it in focused tests.

---

## Migration Plan

- Add `collect_pattern_rule_issues(...)` to `python_ast_collectors.py`.
- Rebase `_collect_generic_helper_issues` onto the shared runtime.
- Add focused runtime coverage and rerun checker tests.
- Run focused `ruff`, focused `pytest`, `openspec validate --changes`, and scoped
  `git diff --check`.

---

## Open Questions

- None for this slice; after it lands, the remaining checker residue is mostly local policy/config
  glue rather than repeated AST runtime mechanics.

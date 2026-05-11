# Design: extract-python-ast-visitor-builder-kernel

---

## Context

The collector-runtime slice already added `collect_visitor_issues`, but
`check_mapping_helper_usage.py` still carried several local visitor shells around it:

- direct text line-read collector
- direct text IO collector
- direct text handle-open collector
- lossy external text collector
- JSON file write collector
- TOML file write collector

Each shell repeated the same per-module visitor lifecycle. The live policy stayed inside the visitor
classes and local resolver tables.

---

## Goals / Non-Goals

**Goals:**

- Reuse the existing visitor-builder kernel instead of preserving local lifecycle wrappers.
- Keep visitor classes, issue labels, path policies, and collector ordering local and explicit.
- Add focused runtime coverage for shared visitor-builder behavior.

**Non-Goals:**

- Introduce another helper layer on top of `collect_visitor_issues`.
- Generalize visitor constructor wiring into a declarative framework.
- Move visitor class definitions or policy predicates out of the checker in this batch.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`, `openspec instructions`, and `openspec validate`
  - live capability ownership under `openspec/specs/proof-lane-execution/`

- Repo-local extensions retained:

  - `di_effect_tooling.repo.python_ast_collectors.collect_visitor_issues` remains the shared runtime
    host
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
    ```

    remains the stable proof entrypoint and local rule host

- Rejected parallel workflow:

  - CEL, CUE, OPA/Rego, or another DSL remain rejected because this slice only removes repeated
    visitor lifecycle shells; another language would add ontology without reducing the live proof
    surface

---

## Decisions

- Rebase all visitor-based mapping-helper collectors directly onto `collect_visitor_issues`.
- Remove local `_visit_*` wrappers that only instantiated a visitor, ran `visit`, and returned
  `issues`.
- Keep visitor construction inline at each collector callsite so constructor arguments stay visible
  and policy-local instead of being hidden behind another abstraction layer.
- Preserve extensionless githook coverage by explicitly threading
  `include_extensionless_roots=GITHOOK_PYTHON_SCAN_ROOTS` through the shared runtime calls.
- Rollback remains localized: any collector can be expanded back into an inline wrapper without
  changing public behavior.

---

## Risks / Trade-offs

- Inline lambdas can be slightly less explicit than named nested builders. Mitigation: keep each
  collector small and constructor arguments vertically aligned.
- Reusing the shared runtime more broadly could accidentally drop allowlist or githook behavior.
  Mitigation: cover governed filtering directly in `test_python_ast_collectors.py` and keep
  checker-focused tests unchanged.
- Over-extracting could blur rule ownership. Mitigation: only the visitor lifecycle shell moves; all
  visitor classes and policy logic stay in the checker.

---

## Migration Plan

- Rebase visitor-based collectors in `check_mapping_helper_usage.py` onto `collect_visitor_issues`.
- Add focused runtime coverage for visitor-builder dispatch and governed filtering.
- Run focused `ruff`, focused `pytest`, `openspec validate --changes`, and scoped
  `git diff --check`.

---

## Open Questions

- None for this slice; after it lands, the next remaining hotspot is likely the generic-helper rule
  row construction or other still-local configuration shells.

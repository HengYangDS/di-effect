# Design: extract-python-ast-taint-scope-kernel

---

## Context

The previous `python_ast_files` slice removed repeated file iteration and parse loops, but
`check_mapping_helper_usage.py` still embeds several near-identical `ast.NodeVisitor`
implementations that differ mainly in:

- whether the inherited scope carries a `set[str]` or `dict[str, str]`
- whether taint propagates through assignments only or through `for` iterables as well
- which rule-specific matcher decides whether one expression taints targets

That remaining duplication is the next structural hotspot in the proof lane.

---

## Goals / Non-Goals

**Goals:**

- Add one narrow shared helper for inherited AST scopes, target-name extraction, and issue
  collection.
- Keep rule-specific source matchers and issue labels inside `check_mapping_helper_usage.py`.
- Reuse the same target-name helper in `python_ast_scan.py` so simple assignment target walking no
  longer exists in two places.
- Preserve current diagnostics, scope boundaries, and checker entrypoints.

**Non-Goals:**

- Introduce a declarative rule engine or external policy DSL for this proof lane.
- Generalize all AST-based repository checks in one batch.
- Change the current allowlist or policy-loading model.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`, `openspec instructions`, `openspec status`, and `openspec validate`
  - live capability ownership under `openspec/specs/proof-lane-execution/`

- Repo-local extensions retained:

  - `di_effect_tooling.repo.python_ast_*` remains the shared repository-owned AST helper family
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
    ```

    remains the stable proof entrypoint and local rule host

- Rejected parallel workflow:

  - A new rule-engine layer or DSL was rejected because this slice is structural AST visitor
    extraction, not a new source of truth for proof policy, and heavier frameworks would add surface
    area faster than they remove it

---

## Decisions

- Add `di_effect_tooling.repo.python_ast_taint` as the shared host for inherited scope stacks,
  issue-formatting visitors, and assignment-target name iteration.
- Keep the shared helper runtime-only: it manages visitor mechanics but does not know mapping-helper
  policy semantics or issue labels.
- Rebase the repeated visitors in `check_mapping_helper_usage.py` incrementally onto the shared
  helper instead of rewriting the rule matchers.
- Move the duplicated assignment-target iterator out of both `check_mapping_helper_usage.py` and
  `python_ast_scan.py` so target walking has one implementation.

---

## Risks / Trade-offs

- A generic helper can become an abstraction sink. Mitigation: keep the public API limited to scope
  inheritance, target-name iteration, and issue buffering used by current proof visitors.
- Over-generalization could blur rule semantics. Mitigation: matchers and issue labels remain local
  to `check_mapping_helper_usage.py`.
- Multi-scope visitors such as JSON file writes can regress if scope push/pop order changes.
  Mitigation: add focused unit tests for inherited set/dict scopes and preserved JSON/TOML visitor
  behavior.

---

## Migration Plan

- Add `python_ast_taint.py` plus focused unit tests for scope inheritance and target-name
  extraction.
- Rebase `python_ast_scan.py` to import the shared target-name iterator.
- Rebase `check_mapping_helper_usage.py` visitors onto the shared mechanics while preserving issue
  labels.
- Run focused lint, tests, and OpenSpec validation before updating task state.

---

## Open Questions

- None for this slice; if another proof checker can reuse the helper in a follow-up change, that
  should happen in a separate change after this extraction settles.

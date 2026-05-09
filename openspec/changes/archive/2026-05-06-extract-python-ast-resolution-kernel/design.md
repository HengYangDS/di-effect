# Design: extract-python-ast-resolution-kernel

---

## Context

`check_mapping_helper_usage.py` now has a cleaner file-scan runtime and a shared taint-scope visitor
kernel, but its middle layer still hand-rolls low-level AST name resolution:

- collect aliases for direct imports and `from ... import ...` statements
- project package aliases to child modules
- resolve dotted `ast.Attribute` chains
- match direct `name(...)` or `module.attr(...)` calls against known aliases
- fetch arguments that may appear positionally or by keyword

Those helpers are structurally reusable and are larger than several of the rule matchers that depend
on them.

---

## Goals / Non-Goals

**Goals:**

- Add one narrow shared helper for AST import/call resolution.
- Rebase `check_mapping_helper_usage.py` onto that helper without changing policy behavior.
- Keep the helper runtime-only and free of mapping-helper issue labels.
- Add focused tests for resolution semantics.

**Non-Goals:**

- Turn the helper into a generic AST framework.
- Rebase every repository proof checker in the same batch.
- Modify the previous file-scan or taint-scope helper contracts unless required for imports.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`, `openspec instructions`, `openspec status`, and `openspec validate`
  - live capability ownership under `openspec/specs/proof-lane-execution/`

- Repo-local extensions retained:

  - `di_effect_tooling.repo.python_ast_*` remains the repository-owned helper family for pure AST
    proof infrastructure
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
    ```

    remains the stable proof entrypoint and local rule host

- Rejected parallel workflow:

  - A new declarative rule engine or policy DSL was rejected because this slice only extracts AST
    name-resolution mechanics; introducing another language would add ontology and migration burden
    without reducing the active proof surface

---

## Decisions

- Add `di_effect_tooling.repo.python_ast_resolution` as the shared host for import alias collection,
  dotted attribute resolution, direct call matching, and positional-or-keyword argument lookup.
- Keep package-specific alias projection in `check_mapping_helper_usage.py` as thin wrappers so the
  helper stays generic but not magical.
- Do not pull `check_compat_capability_authority.py` into this batch even though it has adjacent
  logic; that checker resolves a different proof surface and should move only in its own slice.
- Preserve issue labels and existing collector entrypoints while shrinking the local implementation
  bucket.

---

## Risks / Trade-offs

- Over-generalizing import resolution could hide rule intent. Mitigation: keep module-specific alias
  projection wrappers local and extract only the common AST mechanics.
- Moving call argument helpers could subtly change precedence between positional and keyword lookup.
  Mitigation: add focused unit tests for both forms and preserve current lookup order.
- Sharing attribute resolution could expose latent assumptions in existing wrappers. Mitigation:
  validate through existing mapping-helper proof tests before widening reuse.

---

## Migration Plan

- Add `python_ast_resolution.py` plus focused unit tests.
- Rebase `check_mapping_helper_usage.py` alias/call helpers onto the shared resolution module.
- Run focused lint, pytest, OpenSpec validation, and diff hygiene checks.

---

## Open Questions

- None for this slice; reuse in other proof checks should happen only after this helper stabilizes.

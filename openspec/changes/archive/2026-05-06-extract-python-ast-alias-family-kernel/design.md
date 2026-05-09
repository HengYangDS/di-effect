# Design: extract-python-ast-alias-family-kernel

---

## Context

After the earlier file-scan, taint-scope, resolution, collector-runtime, and pattern extractions,
the remaining checker residue includes a smaller but still repetitive layer: alias-family wrappers
that do nothing except prebind import-projection tables or imported-symbol parameters before calling
the shared AST resolution helper.

The policy differences are local family tables:

- which module path is canonical
- which import projections append which suffixes
- which symbol name is bound from a given source module
- whether allowed symbol sets stay dynamic at the call site

The mechanics are identical. That makes this a good compression slice.

---

## Goals / Non-Goals

**Goals:**

- Reuse the existing resolution kernel more completely instead of hand-writing family wrappers.
- Keep family semantics visible in `check_mapping_helper_usage.py` as local named bindings.
- Reuse mature standard-library machinery where it actually shrinks repository code.
- Preserve checker diagnostics, ordering, and policy ownership.

**Non-Goals:**

- Introduce a new rule language or external evaluation engine.
- Hide policy tables behind a framework that obscures local meaning.
- Fold visitor-builder or collector ordering logic into this same slice.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`, `openspec instructions`, and `openspec validate`
  - live capability ownership under `openspec/specs/proof-lane-execution/`

- Repo-local extensions retained:

  - `di_effect_tooling.repo.python_ast_resolution` remains the repository-owned host for AST
    import/call resolution mechanics
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
    ```

    remains the stable proof entrypoint and local rule host

- Rejected parallel workflow:

  - CEL, CUE, OPA/Rego, or a repo-local DSL remain rejected because this slice only binds repeated
    resolver families; another language would add ontology without reducing the live proof surface

---

## Decisions

- Extend `python_ast_resolution.py` with three bound resolver builders:
  `bind_projected_module_alias_resolver`, `bind_imported_symbol_alias_resolver`, and
  `bind_imported_symbol_alias_map_resolver`.
- Implement those builders with `functools.partial` so the repo reuses a mature stdlib mechanism
  instead of adding custom wrapper classes or another mini-framework.
- Keep family tables and policy naming local to `check_mapping_helper_usage.py`; only the binding
  mechanics move into the shared kernel.
- Allow the alias-map resolver to keep `allowed_symbols` dynamic so callers can bind the source
  module once while still choosing the symbol set locally.
- Rollback stays simple: any bound resolver can be expanded back into an inline wrapper without
  changing checker semantics or interfaces.

---

## Risks / Trade-offs

- `partial` objects are less self-documenting than named functions. Mitigation: keep the family
  names local and descriptive in the checker.
- Overbinding could hide policy choices inside the shared helper. Mitigation: only prebind
  mechanical module/symbol parameters and keep rule-level choices local.
- Alias-map binding could accidentally freeze symbol sets that need to stay caller-controlled.
  Mitigation: expose a dedicated module-bound alias-map builder that leaves `allowed_symbols`
  unbound.

---

## Migration Plan

- Add the bound resolver builders to `python_ast_resolution.py`.
- Rebase alias-family wrappers in `check_mapping_helper_usage.py` onto those builders.
- Add focused unit tests for the new builders and rerun existing checker coverage.
- Run focused `ruff`, focused `pytest`, `openspec validate --changes`, and scoped
  `git diff --check`.

---

## Open Questions

- None for this slice; the next likely hotspot is the remaining visitor-builder shell inside
  `check_mapping_helper_usage.py`.

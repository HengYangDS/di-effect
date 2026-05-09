# Design: extract-python-ast-collector-runtime-kernel

---

## Context

`check_mapping_helper_usage.py` now leans on shared AST file-scan, taint-scope, and resolution
helpers, but it still owns the orchestration layer that sits between those kernels and the local
rule predicates:

- governed Python root iteration plus allowlist filtering
- parsed-module collector dispatch
- reusable boundary-parse visitor plumbing
- final collector ordering across direct-parse, text IO, JSON/TOML, and test-boundary families

That layer is reusable infrastructure. Leaving it inline keeps the proof entrypoint larger than the
rule logic it protects and hides ordering assumptions inside imperative glue.

---

## Goals / Non-Goals

**Goals:**

- Add one narrow shared helper for governed collector orchestration.
- Preserve `check_mapping_helper_usage.py` as the stable rule host and CLI entrypoint.
- Keep issue wording, scan roots, allowlists, and collector order unchanged.
- Add focused tests that lock collector runtime behavior and checker ordering.

**Non-Goals:**

- Build a general AST framework or declarative rule engine.
- Rebase every repository proof checker onto the new helper in the same batch.
- Change the earlier file-scan, taint-scope, or resolution helper contracts beyond direct reuse.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`, `openspec instructions`, and `openspec validate`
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

  - CEL, CUE, OPA/Rego, or a repo-local DSL were rejected because this slice only extracts collector
    orchestration; adding another language would grow ontology without shrinking the active proof
    surface

---

## Decisions

- Add `di_effect_tooling.repo.python_ast_collectors` as the shared host for governed path filtering,
  parsed-module issue collection, and boundary-parse visitor reuse.
- Keep rule predicates, issue labels, path policies, and collector registration local to
  `check_mapping_helper_usage.py` so the helper stays mechanical rather than magical.
- Represent final collector order explicitly through one `_ISSUE_COLLECTORS` registry so ordering
  remains auditable and testable.
- Leave `_collect_generic_helper_issues` as a local rule shell for now; it touches separate helper
  semantics and should only move in its own slice.
- Rollback remains localized: the helper can be inlined back into the checker without changing
  public behavior because no external interface changes.

---

## Risks / Trade-offs

- Over-extracting collector orchestration could blur the line between runtime mechanics and proof
  rules. Mitigation: keep all rule-specific matchers and issue text in the checker.
- Boundary-parse extraction could accidentally drop extensionless githook coverage. Mitigation:
  route collector calls through explicit `include_extensionless_roots` wiring and cover it in
  focused runtime tests.
- Registry-based ordering could drift if new collectors are appended casually. Mitigation: add a
  direct unit test for `_ISSUE_COLLECTORS` ordering.

---

## Migration Plan

- Add `python_ast_collectors.py` with governed scan and boundary-parse orchestration helpers.
- Rebase `check_mapping_helper_usage.py` onto the shared runtime while preserving existing
  diagnostics.
- Add focused runtime and registry tests.
- Run focused `ruff`, focused `pytest`, `openspec validate --changes`, and scoped
  `git diff --check`.

---

## Open Questions

- None for this slice; follow-up compaction of `_collect_generic_helper_issues` should happen in a
  separate batch.

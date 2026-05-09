# Design: stabilize-module-layout-governance-fidelity

---

## Context

`kernel-convergence` surfaced a full-repo module-layout problem, but the findings split into three
separate mechanisms:

- live modules still carry older section vocabulary such as `Models`, `Nodes`, and `Early Helpers`;
- targeted namespace-family expansion correctly widens scan scope, which means even small edits can
  ratchet old debt into view; and
- the current governance tooling treats sanctioned bootstrap wrappers like arbitrary code and can
  even write invalid Python section blocks through generic section-governance scaffolding.

The first category is real debt. The second is an intentional ratchet. The third is tool drift and
must be fixed before the remaining debt can be addressed slice by slice without reintroducing noise.

---

## Goals / Non-Goals

**Goals:**

- Preserve strict module-layout proof semantics while removing bootstrap and alias false positives.
- Keep targeted namespace-family expansion intact so touched families still ratchet old debt.
- Stop `scaffold_section_headers` from mutating module-layout-governed Python files through the
  wrong governance runtime.
- Document the sanctioned bootstrap and alias behavior in tracked SSOT surfaces.

**Non-Goals:**

- Automatically repairing every remaining module-layout issue in touched families.
- Creating a second Python-structure workflow beside the module-layout schema/checker/normalizer.
- Converting generic section-governance into a full Python AST-aware layout engine.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`
  - `openspec validate --changes`
  - live `openspec/specs/proof-baseline/spec.md`

- Repo-local extensions retained:

  - `rules/lint/module_layout.schema.json` remains the tracked SSOT for Python section order,
    aliases, contexts, and path-specific bootstrap exceptions.
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/commands/maintenance/normalize/layout/module.py
    ```

    remains the repo-local normalization surface for governed Python modules.

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance/cli/sections.py
    ```

    remains the generic text-section governance lane for non-Markdown, non-module-layout-governed
    text surfaces.

- Rejected parallel workflow:

  - Continuing to run `scaffold_section_headers --init-missing-sections` against governed Python
    files was rejected because it creates section frames without module-layout semantics or AST
    awareness, which reintroduces layout debt instead of reducing it.

---

## Decisions

- Historical Python section names that already map cleanly onto canonical module-layout sections are
  accepted only as schema aliases (`Types`, `Types & Constants`, `Constants`, `Models`, `Nodes`,
  `Early Helpers`, `Policy Loader`) so the checker and normalizer converge on one vocabulary instead
  of forcing ad hoc per-file waiver logic.
- `tests/conftest.py` resolves through a dedicated `pytest_plugin` context: it keeps test-style
  helper visibility and docstring rules, but remains bootstrap-friendly for the tracked repo
  bootstrap preamble and pytest hook registration.
- Package-owned command modules under `packages/**/repo/**/cli/**` resolve through a dedicated
  `package_cli` context when they are command facades, while library-like CLI runtimes (for example
  architecture graph runtimes, CLI policy metadata, and `__init__` surfaces) stay on the library
  path.
- Once a module resolves through `package_cli`, any remaining `CLI` or `Entrypoint` finding is
  treated as real module debt. The execution fix is to normalize those command facades to explicit
  `CLI` / `Main` / `Entrypoint` sections rather than broadening aliases or relaxing entrypoint
  enforcement again.
- Bootstrap wrapper preambles are recognized structurally by the module-layout rules: import-order
  and divider-required logic ignore sanctioned bootstrap assignments and bootstrap control flow, but
  the gate still fails unrelated top-level code.
- Import-time call exceptions stay schema-driven for proof reporting (`bootstrap_entrypoint` for
  tracked script wrappers; tracked bootstrap helpers for `tests/conftest.py`) instead of becoming
  unchecked global allowlists in the rule runtime.
- `scaffold_section_headers` routes governed Python files to module-layout normalization and leaves
  only generic text artifacts on the section-governance path. This keeps one owner per structure
  surface and removes the overlap that was producing invalid code blocks.

---

## Risks / Trade-offs

- Alias support could preserve old vocabulary longer than desired. Mitigation: aliases stay narrow,
  canonical names remain documented SSOT, and the module normalizer can still rewrite touched files
  toward canonical headers.
- Bootstrap recognition could become too permissive. Mitigation: the rule only ignores a narrow set
  of bootstrap bindings/calls and is backed by focused regression tests for wrappers and
  `tests/conftest.py`.
- Routing scaffolding away from section-governance changes operator behavior. Mitigation: the tool
  still performs automatic delegation, so the workflow remains one command even though the owning
  runtime changes underneath.

---

## Migration Plan

- Update module-layout schema aliases, pytest-plugin targeting, and bootstrap call exceptions.
- Introduce package-owned CLI targeting and keep entrypoint-style CLI/Main rules active for that
  context.
- Normalize package-owned command facades so Typer app/options/commands live under `CLI` and any
  `__main__` guard lives under `Entrypoint`.
- Teach module-layout AST rules to recognize sanctioned bootstrap preambles.
- Route Python scaffolding through the module normalizer.
- Validate with focused pytest and a before/after changed-only module-layout scan.
- Leave the remaining true layout debt for follow-up kernel-convergence slices.

---

## Resolved Question

- Package-owned command modules under `packages/**/repo/**/cli/**` keep the dedicated `package_cli`
  context and are normalized toward explicit `CLI` / `Main` / `Entrypoint` sectioning rather than
  being pushed back onto library layout rules.

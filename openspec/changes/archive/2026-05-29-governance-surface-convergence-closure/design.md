# Design: Governance Surface Convergence Closure

---

## Context

The repository already has the right owner surfaces for this work: config-layout policy, native
Markdown policy, guideline contract policy, format-selection policy, optional-dependency policy,
CLI-framework policy, and skill proofs. The residual problem is that several decisions were still
spread across prose, tests, or operator memory.

---

## Goals / Non-Goals

**Goals:**

- Make the seven requested phases close through existing policy and proof owners.
- Convert repeated questions about Python CI defaults, Pydantic optionality, Cyclopts, `.config/ci`
  layout, semantic links, guideline structure, and evidence storage into machine-checkable facts.
- Keep OpenSpec changes on existing capabilities.

**Non-Goals:**

- Do not migrate every Typer command to Cyclopts without benchmark and parity proof.
- Do not replace JSONL storage before repeated query evidence proves a projection is needed.
- Do not rewrite archived history.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec validate`
  - `openspec archive`
  - live specs under `openspec/specs/`

- Repo-local extensions retained:

  - `di-effect repo openspec official ...` lifecycle wrapper.
  - Repo policy TOML loaders and policy checks.
  - Skill proof ledger under `.config/tooling/repo/skill_proofs.toml`.

- Rejected parallel workflow:

  - A new rules engine, OPA/Rego layer, separate skill, or dependency migration program would add a
    second owner. The existing owners can absorb the invariants.

---

## Decisions

- Keep Python 3.12 as the CI default and Python 3.12-3.14 as portability coverage. Non-portability
  hosted jobs must use the root default; only portability matrix jobs may select other supported
  minors.
- Keep Pydantic optional because the active invariant is runtime-present validation interop, not
  core import baseline expansion.
- Keep Typer as the active command framework until a Cyclopts migration has command inventory,
  help/completion/exit-code, and benchmark evidence across supported Python minors.
- Treat `.config/ci` as a role-based policy surface: `scripts`, `templates/hosted`,
  `templates/project`, `emulators`, and `policies`.
- Extend semantic reference-key validation to active config and reference docs. Keys must explain
  target role, not ordinal position.
- Bind guideline route paths to taxonomy categories. Decision routes may point to decision or
  reference material, not unclassified, index, entrypoint, or metadata surfaces.
- Keep JSONL as the append-only evidence write primitive. Add projections only after repeated
  random-access, join, or long-window query evidence; `orjson` remains benchmark-gated.

---

## Risks / Trade-offs

- Wider Markdown validation can expose existing `[ref-N]` residue. The batch migrates active scoped
  surfaces before enabling the scope.
- Config-layout checks become stricter for `.config/ci`. The allowed paths are explicit to keep
  legitimate role directories stable.
- Deferring Cyclopts may look conservative, but migrating without parity and benchmark proof would
  violate Tao's reuse-before-new and evidence discipline.

---

## Migration Plan

- Update policy TOML owners.
- Extend loaders/checks where policy facts were previously test-local.
- Migrate active Markdown reference keys under the newly governed surfaces.
- Add focused tests for each new enforced boundary.
- Validate OpenSpec, docs, skill scan/proof, layout, and changed-scope policy before archive.

---

## Open Questions

- None. Cyclopts and storage-format migrations are intentionally future evidence-driven changes, not
  unresolved work in this batch.

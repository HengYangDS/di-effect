# Specs

OpenSPEC specs are repo-first design contracts for material behavior changes. SSOT remains
authoritative; specs should link to relevant SSOT/ADR entries.

## When To Write A Spec

- New public APIs or material behavior changes.
- Cross-module refactors that change ownership or dependencies.
- Any change that would be hard to infer from code review alone.

---

## Structure

- Use `openspec/specs/template.md` as the baseline.
- `openspec/specs/` is a control surface: keep only `README.md`, `template.md`, `active/`, and `archive/`.
- Store active numbered specs in `openspec/specs/active/`.
- Move closed or superseded specs to `openspec/specs/archive/` and keep stable links.
- Keep scope tight and list explicit non-goals.
- Record constraints, risks, and validation steps.
- Add references to SSOT/ADR entries instead of duplicating them.
- Required metadata front matter: `id`, `status`, `owner`, `date`, `summary`, `links`, `ssot_refs`.
- Required sections include `Summary`, `Alternatives`, `Acceptance Criteria`, and `Open Questions`.

---

## OpenSpec Workflow

- Follow the OpenSpec workflow in `docs/ssot/guides/reference/12_SPEC_WORKFLOW.md`.
- Use `openspec/specs/template.md` as the baseline for new specs.

---

## Review Expectations

- Specs are the source of truth for intent at the repo level.
- Changes should include a spec delta in `openspec/changes/active/`.
- A spec should be understandable in 2 minutes from `Summary + Goals + Acceptance Criteria`.

---

## Index

- `openspec/specs/active/0001-open-spec-process.md` - OpenSPEC workflow and promotion path to SSOT/ADR.
- `openspec/specs/active/0002-architecture-tooling-structurizr.md` - Superseded by
  `openspec/specs/active/0003-architecture-tooling-likec4.md`.
- `openspec/specs/active/0003-architecture-tooling-likec4.md` - Architecture tooling baseline (LikeC4 CLI + Mermaid
  export).
- `openspec/specs/active/0004-architecture-checks-python.md` - Architecture checks (Import Linter + Pyreverse).
- `openspec/specs/active/0005-quality-tooling-baseline.md` - Quality tooling baseline for coverage, subprocess
  PYTHONPATH wiring, and benchmarks.
- `openspec/specs/active/0006-global-refactor-reuse-decoupling.md` - Global refactor design for reuse/decoupling
  across packages, scripts, examples, tools, and tests.
- `openspec/specs/active/0007-enterprise-agentic-collaboration-platform.md` - Enterprise human + multi-agent
  operating model (GitLab-first, OpenSpec-first, Docker-first, IDE-agnostic).
- `openspec/specs/active/0008-provider-boundary-and-control-plane-lock.md` - Provider-authority execution
  contracts for provider
  boundary productionization and GitLab-first single-master lock.

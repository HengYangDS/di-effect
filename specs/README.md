# Specs

OpenSPEC specs are repo-first design contracts for material behavior changes. SSOT remains
authoritative; specs should link to relevant SSOT/ADR entries.

## When To Write A Spec

- New public APIs or material behavior changes.
- Cross-module refactors that change ownership or dependencies.
- Any change that would be hard to infer from code review alone.

---

## Structure

- Use `specs/template.md` as the baseline.
- Keep scope tight and list explicit non-goals.
- Record constraints, risks, and validation steps.
- Add references to SSOT/ADR entries instead of duplicating them.
- Required metadata front matter: `id`, `status`, `owner`, `date`, `summary`, `links`, `ssot_refs`.
- Required sections include `Summary`, `Alternatives`, `Acceptance Criteria`, and `Open Questions`.

---

## SpecKit Workflow

- Follow the repo-local SpecKit workflow and phases in
  `docs/ssot/guides/reference/12_SPEC_WORKFLOW.md`.
- Use the SpecKit checkpoints section in `specs/template.md`.

---

## Review Expectations

- Specs are the source of truth for intent at the repo level.
- Changes should include a spec delta in `changes/`.
- A spec should be understandable in 2 minutes from `Summary + Goals + Acceptance Criteria`.

---

## Index

- `specs/0001-open-spec-process.md` - OpenSPEC workflow and promotion path to SSOT/ADR.
- `specs/0002-architecture-tooling-structurizr.md` - Superseded by
  `specs/0003-architecture-tooling-likec4.md`.
- `specs/0003-architecture-tooling-likec4.md` - Architecture tooling baseline (LikeC4 CLI + Mermaid
  export).
- `specs/0004-architecture-checks-python.md` - Architecture checks (Import Linter + Pyreverse).
- `specs/0005-quality-tooling-baseline.md` - Quality tooling baseline for coverage, subprocess
  PYTHONPATH wiring, and benchmarks.
- `specs/0006-global-refactor-reuse-decoupling.md` - Global refactor design for reuse/decoupling
  across packages, scripts, examples, tools, and tests.
- `specs/0007-enterprise-agentic-collaboration-platform.md` - Enterprise human + multi-agent
  operating model (GitLab-first, OpenSpec-first, Docker-first, IDE-agnostic).
- `specs/0008-provider-boundary-and-control-plane-lock.md` - Provider-authority execution
  contracts for provider
  boundary productionization and GitLab-first single-master lock.

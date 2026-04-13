# Design: Agent-Agnostic OpenSpec Skills

______________________________________________________________________

## Context

The repository already uses official OpenSpec CLI semantics correctly for active changes,
live specs, and archive closeout. The remaining flaw is not structural but contractual:
tracked docs and live specs still elevate a Codex-specific generated workspace directory
to a normative role. That blocks agent-agnostic reuse because the repository truth now
depends on one host's local adapter shape.

At the same time, several runtime defaults still embed Codex in names even though the
underlying behavior is backend-neutral. That makes multi-agent support look broader in
principle than it is in practice.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- make tracked OpenSpec workflow guidance reusable across agent backends and projects;
- keep official OpenSpec CLI semantics primary;
- move backend-specific adapters out of repository truth and into optional local state;
- enforce the contract with a live quality gate;
- rename default runtime identifiers and artifact roots to backend-neutral forms.

**Non-Goals:**

- ship a new vendor-specific adapter framework;
- remove historical archive evidence that mentions prior Codex usage;
- fork OpenSpec or replace its built-in change lifecycle.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`
  - `openspec status --change <slug> --json`
  - `openspec instructions <artifact> --change <slug> --json`
  - `openspec validate`
  - `openspec archive`

- Repo-local extensions retained:

  - `openspec/schemas/di-effect-spec-driven/`
  - `skills/openspec-*` shared workflow skills
  - `skills/di-effect-openspec-workflow/` repository-specific extension skill
  - `scripts.maintenance.archive_openspec_change`
  - repository checks for capability completeness, archive cleanup, and backend neutrality

- Rejected parallel workflow:

  - any design that re-centers `.codex/` or another vendor root as repository
    truth, because it would duplicate lifecycle semantics already owned by official OpenSpec
    and destroy cross-agent reuse.

______________________________________________________________________

## Decisions

- Introduce tracked shared OpenSpec action skills under `skills/openspec-*`.
  Rationale: the generic workflow contract should live in one tracked location that any
  backend can consume.
- Keep `skills/di-effect-openspec-workflow/` as the repository extension layer rather than
  the only OpenSpec workflow skill.
  Rationale: this preserves cross-project reuse by separating generic CLI workflow from
  di-effect-specific policy.
- Modify live `agentic` and `governance` specs to remove Codex-specific root directory
  requirements.
  Rationale: the spec layer must describe durable behavior, not one host's generated local
  implementation detail.
- Add a live guidance validator that fails when tracked surfaces depend on `.codex/`,
  another backend-specific root, or vendor-specific OpenSpec init commands.
  Rationale: without an automated gate, backend bias will re-enter through docs and skills.
- Rename runtime defaults from `codex-local` to `agent-local` and
  `codex_session_handoffs` to `agent_session_handoffs`.
  Rationale: default values should reflect the actual abstraction boundary.

______________________________________________________________________

## Risks / Trade-offs

- Existing local habits may still rely on `.codex/`.
  Mitigation: keep local adapters optional and untracked, but stop treating them as the
  canonical workflow.
- A stricter neutrality gate can fail existing live docs if scope is too broad.
  Mitigation: scope the check to tracked current-truth workflow surfaces, not archives or
  historical research.
- Renaming handoff roots can break callers that hard-code old paths.
  Mitigation: update all governed defaults and tests in the same change.

______________________________________________________________________

## Migration Plan

- Create shared tracked OpenSpec skills under `skills/openspec-*`.
- Rewrite repository OpenSpec guidance to anchor on CLI plus tracked skills.
- Add and test a backend-neutrality check for live workflow surfaces.
- Rename runtime defaults and handoff root defaults to agent-neutral names.
- Run focused validation, then archive the change through the official closeout wrapper.

______________________________________________________________________

## Open Questions

- Whether future OpenSpec releases will offer an official backend-neutral skill export
  surface that can replace some tracked shared skills directly.

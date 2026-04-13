# Delta for agentic

______________________________________________________________________

## MODIFIED Requirements

### Requirement: OpenSpec Workflow Skills Stay Agent-Agnostic

Tracked OpenSpec workflow execution MUST use official CLI semantics plus tracked shared
workflow skills that are independent of any vendor-specific root directory.

#### Scenario: Shared workflow skills are tracked once

- GIVEN the repository publishes tracked OpenSpec workflow skills
- WHEN a maintainer inspects the canonical workflow layer
- THEN the shared propose, apply, archive, and explore skills MUST live under
  `skills/openspec-*/`
- AND those skills MUST operate through official `openspec` CLI status, instruction,
  validation, and archive surfaces
- AND they MUST NOT require `.codex/` or another vendor-specific root as
  repository truth

#### Scenario: Repository guidance extends the shared workflow contract

- GIVEN the repository documents di-effect-specific OpenSpec conventions
- WHEN it references change propose, apply, archive, or explore behavior
- THEN it MUST anchor that guidance on the shared tracked skills plus the official CLI
- AND repository-specific guidance under `skills/di-effect-openspec-workflow/` remains an
  extension layer rather than the only workflow source

______________________________________________________________________

## ADDED Requirements

### Requirement: Provider-Neutral Agent Defaults

Default runtime identifiers and artifact roots for agentic automation MUST remain neutral
with respect to the hosting backend.

#### Scenario: Agent identity fallback is generic

- GIVEN `run_agentic_workflow.py` runs without `AGENT_ID`
- WHEN it resolves the fallback identifier
- THEN it MUST use a backend-neutral default such as `agent-local`
- AND the emitted assumption or evidence MUST not encode a specific provider name

#### Scenario: Handoff artifact root is generic

- GIVEN handoff recovery tooling resolves its default report root
- WHEN no override is supplied
- THEN it MUST write beneath `var/reports/agent_session_handoffs`
- AND governed checks and policy flags MUST use the same neutral default root

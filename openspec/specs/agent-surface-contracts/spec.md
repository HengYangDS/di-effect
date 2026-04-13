# Agent Surface Contracts Specification

______________________________________________________________________

## Purpose

Backend-neutral repository agent entrypoints, shared workflow skills, canonical skill interfaces, and neutral agent defaults.

______________________________________________________________________

## Requirements

### Requirement: Backend-Neutral Root Activation

The repository OpenSpec workflow MUST publish one backend-neutral root activation entrypoint that directs hosts to official lifecycle surfaces, tracked shared skills, and machine-readable manifests without requiring a vendor-specific wrapper root as repository truth.

#### Scenario: Root activation points to canonical tracked surfaces

- GIVEN a host or maintainer opens the repository at the root
- WHEN it resolves the tracked OpenSpec workflow entrypoint
- THEN the repository MUST publish a backend-neutral root file such as
  [`AGENTS.md`](../../../AGENTS.md)
- AND that entrypoint MUST point to canonical tracked surfaces under [`openspec/`](../../),
  [`skills/`](../../../skills/), and existing machine-readable manifests instead of
  vendor-specific wrapper directories

#### Scenario: Backend wrappers stay optional

- GIVEN Codex, OpenAI, or another backend needs local wrapper files
- WHEN maintainers inspect repository truth
- THEN backend-specific wrapper roots MUST remain optional consumers or generated views
- AND the repository MUST NOT require `.codex/` or another backend-named root as canonical truth

### Requirement: Neutral Skill Interface Contract

Tracked repository skills MUST publish one backend-neutral canonical machine interface that any supported backend can consume.

#### Scenario: Canonical skill interface uses a neutral path

- GIVEN a tracked skill publishes machine-readable agent metadata
- WHEN a maintainer inspects the canonical tracked interface
- THEN it MUST live at `skills/<skill>/agents/interface.yaml`
- AND the canonical file path MUST NOT encode a backend name

#### Scenario: Generated inventories keep the neutral interface path

- GIVEN the repository validates tracked skill inventories or manifests
- WHEN the canonical interface path is projected into those generated views
- THEN the inventory MUST keep the neutral `skills/<skill>/agents/interface.yaml` path
- AND backend-specific filenames MUST NOT become the tracked source of truth

### Requirement: Shared OpenSpec Workflow Skills Stay Agent-Agnostic

Tracked OpenSpec workflow execution MUST use official CLI semantics plus tracked shared workflow skills that are independent of any vendor-specific wrapper root.

#### Scenario: Shared workflow skills are tracked once

- GIVEN the repository publishes tracked OpenSpec workflow skills
- WHEN a maintainer inspects the canonical workflow layer
- THEN the shared propose, apply, archive, and explore skills MUST live under `skills/openspec-*/`
- AND those skills MUST operate through official `openspec` CLI status, instruction, validation, and archive surfaces

#### Scenario: Repository guidance extends the shared workflow contract

- GIVEN the repository documents di-effect-specific OpenSpec conventions
- WHEN it references change propose, apply, archive, or explore behavior
- THEN it MUST anchor that guidance on the shared tracked skills plus the official CLI
- AND repository-specific guidance may extend but MUST NOT replace the shared workflow contract

### Requirement: Provider-Neutral Agent Defaults

Tracked backend-neutral agent defaults MUST live with the shared agent surface contract rather than with control-plane state or provider boundaries.

#### Scenario: Agent identity fallback is generic

- GIVEN agentic workflow tooling runs without `AGENT_ID`
- WHEN it resolves the fallback identifier
- THEN it MUST use a backend-neutral default such as `agent-local`
- AND the emitted assumption or evidence MUST NOT encode a specific provider name

#### Scenario: Handoff artifact root is generic

- GIVEN handoff recovery tooling resolves its default report root
- WHEN no override is supplied
- THEN it MUST write beneath `var/reports/agent_session_handoffs`
- AND governed checks and policy flags MUST use the same neutral default root

### Requirement: Propose Workflow Frontloads Subject And Reuse Decisions

Tracked shared propose workflow guidance MUST frontload stable `subject=` and explicit `reuse=`
decisions before proposal or delta-spec drafting begins.

#### Scenario: shared propose skill prompts routing preflight first

- GIVEN a maintainer or agent uses the tracked shared propose skill
- WHEN it prepares a new or existing change for drafting
- THEN it MUST resolve the stable `subject=` for each intended capability bullet first
- AND it MUST choose the explicit `reuse=` decision before drafting proposal or spec artifacts

#### Scenario: propose preflight stays anchored on official OpenSpec semantics

- GIVEN the repository publishes repo-local OpenSpec workflow guidance
- WHEN that guidance references propose behavior
- THEN it MUST keep official OpenSpec CLI status and instruction surfaces as execution authority
- AND it MUST NOT introduce a second proposal lifecycle outside the official CLI

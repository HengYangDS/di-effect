# Delta for agentic

______________________________________________________________________

## ADDED Requirements

### Requirement: Tracked Skill Interfaces Stay Backend-Neutral

Tracked repository skills MUST publish one backend-neutral canonical machine interface
that any supported agent backend can consume.

#### Scenario: Canonical skill interface uses a neutral path

- GIVEN a tracked skill publishes machine-readable agent metadata
- WHEN a maintainer inspects the canonical tracked interface
- THEN it MUST live at `skills/<skill>/agents/interface.yaml`
- AND the canonical file path MUST NOT encode a backend name

#### Scenario: Backend-specific wrappers stay optional

- GIVEN Codex, OpenAI, or another backend needs a local wrapper
- WHEN maintainers inspect repository truth
- THEN backend-specific wrappers MUST remain optional consumers or derived artifacts
- AND the tracked shared skill contract MUST continue to come from `skills/<skill>/agents/interface.yaml`

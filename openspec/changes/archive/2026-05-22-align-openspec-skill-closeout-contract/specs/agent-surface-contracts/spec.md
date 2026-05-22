# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Neutral Skill Interface Contract

Tracked repository skills MUST publish one backend-neutral canonical machine interface that any
supported backend can consume.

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

#### Scenario: closeout commands stay synchronized across skill surfaces

- GIVEN a retained skill declares required closeout commands in its `SKILL.md`
- WHEN the skill activation contract or proof ledger describes that closeout path
- THEN those machine-readable surfaces MUST name the same required command family
- AND proof cases MUST validate newly required closeout command surfaces instead of leaving them as
  prose-only obligations

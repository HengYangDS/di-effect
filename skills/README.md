# Skills

Tracked repository skills live here as the agent-agnostic workflow layer.

These skills extend repository behavior and documentation. They are the canonical
tracked workflow layer for this repository.

---

## Operating Model

- Canonical tracked skills live under `skills/<skill-name>/`.
- Shared OpenSpec action skills live under `skills/openspec-*`.
- Repository-specific extensions live under `skills/di-effect-*`.
- Optional host-specific wrappers may consume these skills locally, but wrapper roots are
  not repository source of truth.
- Repository skills must stay tool-neutral where possible and describe how they extend
  official capabilities.

---

## Available Skills

- [openspec-apply-change](openspec-apply-change/SKILL.md)
- [openspec-archive-change](openspec-archive-change/SKILL.md)
- [openspec-explore](openspec-explore/SKILL.md)
- [openspec-propose](openspec-propose/SKILL.md)
- [di-effect-agentic-team-bootstrap](di-effect-agentic-team-bootstrap/SKILL.md)
- [di-effect-control-plane-coordination](di-effect-control-plane-coordination/SKILL.md)
- [di-effect-feature-delivery](di-effect-feature-delivery/SKILL.md)
- [di-effect-mcp-profile-ops](di-effect-mcp-profile-ops/SKILL.md)
- [di-effect-openspec-workflow](di-effect-openspec-workflow/SKILL.md)
- [di-effect-quality-gate-triage](di-effect-quality-gate-triage/SKILL.md)
- [di-effect-skill-evolution-ops](di-effect-skill-evolution-ops/SKILL.md)
- [di-effect-ssot-doc-governance](di-effect-ssot-doc-governance/SKILL.md)

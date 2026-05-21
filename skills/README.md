# Skills

Tracked repository skills live here as the agent-agnostic workflow layer.

These skills extend repository behavior and documentation. They are the canonical tracked workflow
layer for this repository.

---

## Operating Model

- Canonical tracked skills live under [`skills/`](./) as `skills/<skill-name>/`.
- Shared OpenSpec action skills are listed in [Available Skills](#available-skills) under the
  `openspec-*` family.
- Repository-specific extensions are listed in [Available Skills](#available-skills) under the
  `di-effect-*` family.
- Canonical machine interfaces live under each skill directory as
  `skills/<skill>/agents/interface.yaml`.
- Optional skill evaluation contracts live beside the skill body as `skills/<skill>/eval.yaml`. They
  prove activation fit, negative controls, boundary routing, and closure validation without
  replacing the activation coverage SSOT. Validate present contracts and inspect high-impact
  coverage recommendations with `di-effect repo opportunity skill-eval --check --fail-on-findings`;
  project coverage backlog rows with `di-effect repo opportunity skill-eval-sync`.
- Machine-readable activation and governance phases live in
  [`.config/tooling/repo/skill_activation_contracts.toml`][ref-1]; public `di-effect ...`
  changed-scope workflows auto-frontload the current working-tree governance facts, active skills,
  and phase obligations, including untracked files. Outside that command plane, resolve applicable
  skills explicitly with `di-effect control-plane check skill-activation --working-tree-scope` or
  `di-effect control-plane check skill-activation [<paths> ...]`.
- The neutral repo entrypoint is root [`AGENTS.md`](../AGENTS.md), which points hosts here plus the
  workflow docs and machine manifest.
- Do not treat backend-specific wrapper roots as repository truth; the canonical OpenSpec skill
  entries in [Available Skills](#available-skills) carry the full tracked OpenSpec workflow bodies.
- Shared OpenSpec action skills stay anchored on official `openspec` CLI surfaces such as `status`,
  `instructions`, `validate`, `archive`, and schema/template inspection commands when those are
  relevant to the workflow.
- `local-skills` MCP resolves this tracked layer through `SKILLS_DIR`, whose default render target
  in this repository is `<repo>/skills`.
- Optional host-specific wrappers may consume these skills locally, but wrapper roots are not
  repository source of truth.
- Repository skills must stay tool-neutral where possible and describe how they extend official
  capabilities.
- Every `SKILL.md` must include `## References`. When `references/` exists, that section links each
  bundled reference directly. When no bundled reference is needed, the section must declare
  `No bundled references` and explain the live authority to read instead.
- Keep `references/` one level deep. Reference files over 100 lines include a `## Contents` section
  near the top so agents can choose the needed detail without loading the whole file blindly.
- `SKILL.md` frontmatter `name` must match its directory, and `description` must include explicit
  `Use when` trigger guidance. The interface `default_prompt` must start with `Use $<skill-name>` so
  host-facing skill chips invoke the same canonical skill identity as the body.

---

## Available Skills

- [openspec-apply-change](openspec-apply-change/SKILL.md)
- [openspec-archive-change](openspec-archive-change/SKILL.md)
- [openspec-explore](openspec-explore/SKILL.md)
- [openspec-propose](openspec-propose/SKILL.md)
- [di-effect-agentic-team-bootstrap](di-effect-agentic-team-bootstrap/SKILL.md)
- [di-effect-control-plane-coordination](di-effect-control-plane-coordination/SKILL.md)
- [di-effect-feature-delivery](di-effect-feature-delivery/SKILL.md)
- [di-effect-ci-emulator-drift-triage](di-effect-ci-emulator-drift-triage/SKILL.md)
- [di-effect-mcp-profile-ops](di-effect-mcp-profile-ops/SKILL.md)
- [di-effect-openspec-workflow](di-effect-openspec-workflow/SKILL.md)
- [di-effect-repo-baseline-governance](di-effect-repo-baseline-governance/SKILL.md)
- [di-effect-quality-gate-triage](di-effect-quality-gate-triage/SKILL.md)
- [di-effect-skill-evolution-ops](di-effect-skill-evolution-ops/SKILL.md)
- [di-effect-ssot-doc-governance](di-effect-ssot-doc-governance/SKILL.md)

[ref-1]: ../.config/tooling/repo/skill_activation_contracts.toml

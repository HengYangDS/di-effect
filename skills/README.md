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
- Skill proofs live in [`.config/tooling/repo/skill_proofs.toml`][ledger-skill-proofs]. They prove
  activation fit, negative controls, boundary routing, allowed composition, conflict resolution, and
  closure validation without replacing the activation coverage SSOT. Validate present proof suites
  and inspect high-impact coverage and relation recommendations with
  `di-effect repo opportunity skill-proof --check --fail-on-findings`; project proof backlog rows
  with `di-effect repo opportunity skill-proof-sync`.
- Machine-readable activation and governance phases live in
  [`.config/tooling/repo/skill_activation_contracts.toml`][contract-skill-activation]; public
  `di-effect ...` changed-scope workflows auto-frontload the current working-tree governance facts,
  active skills, and phase obligations, including untracked files. Outside that command plane,
  resolve applicable skills explicitly with
  `di-effect control-plane check skill-activation --working-tree-scope` or
  `di-effect control-plane check skill-activation [<paths> ...]`.
- The activation contract is also the subject-ownership SSOT. Each active governed skill subject has
  exactly one `authority = "primary"` owner, while `may_coactivate`, `supports`, and `excludes`
  declare all allowed composition between skills.
- The neutral repo entrypoint is root [Agent Entry Points](../AGENTS.md), which points hosts here
  plus the workflow docs and machine manifest.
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

- [openspec-change-apply](openspec-change-apply/SKILL.md)
- [openspec-change-archive](openspec-change-archive/SKILL.md)
- [openspec-change-explore](openspec-change-explore/SKILL.md)
- [openspec-change-propose](openspec-change-propose/SKILL.md)
- [di-effect-agent-workspace-bootstrap](di-effect-agent-workspace-bootstrap/SKILL.md)
- [di-effect-control-plane-task-coordination][skill-control-plane-task-coordination]
- [di-effect-code-change-implementation](di-effect-code-change-implementation/SKILL.md)
- [di-effect-quality-gate-triage](di-effect-quality-gate-triage/SKILL.md)
- [di-effect-ci-runtime-parity-diagnosis][skill-ci-runtime-parity-diagnosis]
- [di-effect-mcp-profile-projection](di-effect-mcp-profile-projection/SKILL.md)
- [di-effect-openspec-governance](di-effect-openspec-governance/SKILL.md)
- [di-effect-repo-infrastructure-governance][skill-repo-infrastructure-governance]
- [di-effect-skill-portfolio-governance](di-effect-skill-portfolio-governance/SKILL.md)
- [di-effect-knowledge-surface-governance][skill-knowledge-surface-governance]

[contract-skill-activation]: ../.config/tooling/repo/skill_activation_contracts.toml
[ledger-skill-proofs]: ../.config/tooling/repo/skill_proofs.toml
[skill-ci-runtime-parity-diagnosis]: di-effect-ci-runtime-parity-diagnosis/SKILL.md
[skill-control-plane-task-coordination]: di-effect-control-plane-task-coordination/SKILL.md
[skill-knowledge-surface-governance]: di-effect-knowledge-surface-governance/SKILL.md
[skill-repo-infrastructure-governance]: di-effect-repo-infrastructure-governance/SKILL.md

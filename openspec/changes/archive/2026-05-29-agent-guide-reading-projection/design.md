# Design: Agent Guide Reading Projection

---

## Context

The recent rules convergence work moved rules-root and guideline lookup taxonomies into
`.config/tooling/repo/agent_guide_contract.toml` and renders their Markdown views through
`di-effect docs auto-blocks`. `rules/agents/agents.md` still carries two similar closed lists by
hand, which leaves a small but recurring split authority in the agent entrypoint.

---

## Goals / Non-Goals

**Goals:**

- Keep one contract owner for agent guide authority order and required-reading rows.
- Reuse the existing docs auto-block runtime and governance config.
- Preserve the agent guide as the authored execution entrypoint.

**Non-Goals:**

- Do not create a new guide registry or rules renderer.
- Do not move open-ended operating prose into TOML.
- Do not change task worktree, control-plane, or skill activation behavior.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official validate <change> --strict`
  - `di-effect repo openspec official archive <change> --yes`

- Repo-local extensions retained:

  - `.config/tooling/repo/agent_guide_contract.toml` as the guide contract owner.
  - `di-effect docs auto-blocks` as the bounded Markdown projection runtime.
  - `di-effect control-plane check guide` as the guide contract gate.

- Rejected parallel workflow:

  - A standalone agent-guide generator is rejected because the existing auto-block runtime already
    owns bounded Markdown projections.

---

## Decisions

- Replace flat `agent_guide.authority_order` and `agent_guide.required_reading` lists with
  structured rows so display labels, path labels, and local details have one source.
- Derive legacy tuple projections from those rows inside the existing policy loader so existing
  guide checks keep consuming canonical path tuples.
- Render only the closed lookup rows. Conflict handling, execution defaults, coordination behavior,
  and reporting rules remain authored Markdown.

---

## Risks / Trade-offs

- Risk: structured TOML can become a prose dumping ground. Mitigation: only closed row fields move;
  explanatory prose remains in `rules/agents/agents.md`.
- Risk: rendered Markdown could drift from TOML. Mitigation: each block is registered in docs
  governance and validated by `di-effect docs auto-blocks --check`.

---

## Migration Plan

- Add structured row metadata and derived tuple loading.
- Register and render the two agent-guide auto-blocks.
- Replace the Markdown lists with bounded generated blocks.
- Validate focused tests, guide checks, docs checks, OpenSpec checks, and changed-scope policy.

---

## Open Questions

- None.

# Design: resolve-design-prep-stale-command-policy-configs

---

## Context

After the stale-config-small-slice closeout, the config-policy bucket has 15 open paths. This change
handles six paths where direct comparison shows the retained design-prep variant would regress
current `dev` contracts:

- public env operations move from `di-effect env ...` back to removed script modules;
- agent guidance drops active Tao/directive/py36/command-plane guardrails;
- CLI config forgets the broader runtime-support entrypoint token set;
- lint policy restores scripts-era and stale `changes` scopes;
- module dependency policy describes obsolete flat repo modules;
- work tracking reopens YouTrack compatibility as an allowed provider and removes MCP routing.

The other nine config-policy paths remain queued because they may still contain useful design
material or require implementation work rather than an accounting-only decision.

---

## Goals / Non-Goals

**Goals:**

- Close stale command/policy config entries through exact tracked decisions.
- Preserve current command-plane, py36 LTS, provider, lint, and module-boundary authority.
- Keep potentially useful future config deltas open for dedicated review.

**Non-Goals:**

- Copying retained config files from the design-prep worktree.
- Implementing DocOS rebalance, repo-root BP-030, or capability-alias changes.
- Broadly rejecting the entire remaining config-policy bucket.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Active change folder under `openspec/changes/`.
  - Capability delta for `control-plane-coordination`.
  - Official archive workflow for closeout.

- Repo-local extensions retained:

  - `.config/tooling/repo/design_prep_resolutions.toml` as the tracked decision ledger.
  - Design-prep terminal and triage commands as read-only accounting reports.

- Rejected parallel workflow:

  - Do not add a second stale-config ledger. Exact-path resolution rows are enough for this bounded
    slice.

---

## Decisions

- Use `rejected` rather than `absorbed`: these retained variants are not canonical replacements and
  would roll current policy backward if copied.
- Use exact paths only: the remaining config-policy paths include possible future design material
  and must stay queued.
- Treat YouTrack material as compatibility residue unless a future provider-boundary proposal
  deliberately reopens it.

---

## Risks / Trade-offs

- Risk: a rejected file contains a small wording improvement. Mitigation: the retained design-prep
  worktree remains available as evidence, while behavior and policy must change through canonical
  current files.
- Risk: closing stale config entries hides broader config-policy work. Mitigation: terminal
  absorption explicitly lists the still-open design-value families.

---

## Migration Plan

- Add six exact tracked resolution decisions.
- Update the terminal absorption note.
- Validate OpenSpec and design-prep reports.
- Archive the change through the official workflow.

---

## Open Questions

- None.

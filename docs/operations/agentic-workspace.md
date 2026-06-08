---
Status: stable
Date: 2026-04-14
---

# Agentic Team Workspace

- **Status**: Active
- **Last Updated**: 2026-05-05
- **Reference map**: [Docs Index](../README.md)

Purpose: define the local-first best-practice pattern for "you + multiple agents" using JetBrains,
MCP, Skills, task worktrees, and provider-neutral collaboration with minimal manual setup.

## First Principles

1. Chats are executors, not state stores.
1. Source of truth must live outside chat in trackable systems (`Chronicle + owner surfaces`).
1. Every `done` needs evidence (commit/test/doc/output path).
1. Roles are isolated by responsibility and required MCP tools.
1. Bootstrap must be reproducible across projects.

---

## Runtime Architecture

1. Repo-local control plane + task worktrees: default local execution and coordination authority.
1. MCP profiles: current policy-mapped instances are `agentic-memory` (local default) /
   `agentic-team` (GitLab projection).
1. SSOT split: [`.config/tooling/repo/work_tracking.toml`][config-work-tracking-config] owns
   `work_provider -> MCP profile` policy, while
   [`.config/tooling/mcp/assembly.toml`](../../.config/tooling/mcp/assembly.toml) owns profile
   composition and gate requirements.
1. Skills: reusable operating procedures ([`skills/README.md`](../../skills/README.md)).
1. Role matrix runtime file: `var/tools/control_plane/team/role-matrix.json`.

---

## Verified Bootstrap

```bash
di-effect repo check runtime work-tracking provider-status \
  --provider control_plane \
  --mcp-profile agentic-memory \
  --json-output
di-effect repo check mcp render --profile agentic-memory
di-effect workspace mcp sync-pkgdata --check
di-effect workspace mcp sync-examples --check
di-effect workspace mcp sync-local-clients --check --profile agentic-memory
```

GitLab projection path:

```bash
# current policy-mapped gitlab profile
di-effect repo check runtime work-tracking provider-status \
  --provider gitlab \
  --mcp-profile agentic-team \
  --allow-adapter-mode \
  --json-output
di-effect repo check mcp render --profile agentic-team
```

Refresh the selected local client profile only after provider status and profile composition match
the intended workspace mode:

```bash
di-effect workspace mcp sync-local-clients --profile agentic-memory
```

Bootstrap verification performs:

1. Verify work-provider to MCP-profile policy mapping.
1. Validate the MCP render contract for the selected profile.
1. Verify generated MCP pkgdata, examples, and repo-local client projections.
1. Materialize runtime role matrix from the tracked template.

---

## Porting to Other Projects

1. Copy these paths into target repo:
   [`.config/tooling/control_plane/team/README.md`][config-team-readme] and
   [`.config/tooling/control_plane/team/role-matrix.template.json`][config-role-matrix-template-registry].
1. Keep role template + skill list project-specific.
1. Keep one provider-neutral local profile plus one explicit GitLab projection profile.
1. Re-run the verified bootstrap checks in the new repo root.

---

## Minimal Operating Discipline

1. Start each task from a tracked task worktree plus persisted context refs.
1. Update the canonical local control plane first; project outward only when the relevant scope
   requires it.
1. Reopen instead of silently editing done items.
1. Review blocked items with explicit unblock condition and owner.

---

## Long-Run AI Chat Execution

Use the autonomy long-run checkpoint when a PyCharm AI Chat or similar host must execute several
phases without repeatedly stopping for human interaction. The chat remains the executor; the
checkpoint is the compact state carrier.

```bash
di-effect repo autonomy longrun \
  --goal current-task \
  --phase openspec:OpenSpec:completed \
  --phase implementation:Implementation:in_progress \
  --evidence-ref openspec/changes/mechanize-agentic-longrun-execution/proposal.md
```

The command writes:

1. `var/artifacts/autonomy/longrun/latest_checkpoint.json`
1. `var/artifacts/autonomy/longrun/events.jsonl`

The checkpoint records schema, goal, phase rows, completed phase count, active phase, evidence refs,
next action, and resume command. It references workcells and evidence by path instead of embedding
full chat transcripts or large logs. It does not execute proof commands, providers, subprocesses,
mutations, rollback, branch operations, block mode, or auto mode.

For production long-running batches, include the role, owner, proof, closeout, and evidence gate
fields so the next actor can continue without reading the provider transcript:

```bash
di-effect repo autonomy longrun \
  --goal current-task \
  --role coordinator \
  --owner-surface packages/di-effect-tooling \
  --phase implementation:Implementation:in_progress \
  --proof-command "./di-effect test run tests/unit/di_effect_tooling/repo/autonomy/test_longrun.py" \
  --validation-command "./di-effect repo openspec official validate --changes" \
  --required-evidence-ref var/evidence/current-task/proof.json \
  --evidence-ref var/evidence/current-task/proof.json \
  --closeout-command "di-effect repo task-branch closeout task/current-task" \
  --capsule
```

Use the read-only views when the host needs the next step but should not load the full checkpoint:

```bash
di-effect repo autonomy longrun --resume-from var/artifacts/autonomy/longrun/latest_checkpoint.json --status
di-effect repo autonomy longrun --resume-from var/artifacts/autonomy/longrun/latest_checkpoint.json --next
di-effect repo autonomy longrun --resume-from var/artifacts/autonomy/longrun/latest_checkpoint.json --capsule --output json
```

Before continuing a multi-worktree batch, inspect the bounded coordination status:

```bash
di-effect repo autonomy coordination-status --output json
```

That status projection is read-only. It summarizes current branch/head, bounded worktree state,
active OpenSpec change ids, latest long-run checkpoint state, and the immediate attention category.

Before choosing the next dual-rail implementation slice, inspect the current runtime readiness:

```bash
di-effect repo transition readiness --output summary
di-effect repo transition readiness --rail capability --output json
```

That readiness projection is also read-only. It derives current LTS support from governance and
capability pack manifests, marks provider execution, provider persistence, mutation, rollback,
block, and auto as unsupported until governed slices implement them, and keeps P312 or target
backend selections behind the activation gate.

Operational pattern:

1. After each completed phase, run `di-effect repo autonomy longrun` with the completed phase and
   evidence refs.
1. At resume time, run
   `di-effect repo autonomy longrun --resume-from
   var/artifacts/autonomy/longrun/latest_checkpoint.json`
   to emit the compact active-phase card without writing a new checkpoint.
1. Read `next_action` from the checkpoint and continue automatically when no human judgment boundary
   is present.
1. Use `--no-autocontinue` only when the next step crosses authority, destructive, security, public
   API, or incompatible-owner boundaries.
1. Put transition workcell refs in `--workcell-ref` when a phase is driven by
   `di-effect repo transition workcell`.
1. Use `--required-evidence-ref` for proof gates that must be present before automatic continuation.
1. Use `--blocker` when continuation is unsafe; the next-action card will report that autocontinue
   is not allowed.

## Transition Capsules

Governance and capability rails both lower into transition workcells. For agentic handoff, prefer
the capsule view before loading the full run payload:

```bash
di-effect repo transition workcell --profile profile.json --capsule --output json
```

For external project governance:

```bash
di-effect repo transition workcell \
  --kind external-governance \
  --profile governance-profile.json \
  --effect-level apply \
  --filesystem-runtime \
  --capsule
```

The capsule records rail, pack, profile, subject refs, contract refs, proof ids, evidence refs,
provider membrane status, mutation gate status, and next action. It does not grant provider
execution, persistence, rollback, block mode, auto mode, or mutation authority.

[config-role-matrix-template-registry]: ../../.config/tooling/control_plane/team/role-matrix.template.json
[config-team-readme]: ../../.config/tooling/control_plane/team/README.md
[config-work-tracking-config]: ../../.config/tooling/repo/work_tracking.toml

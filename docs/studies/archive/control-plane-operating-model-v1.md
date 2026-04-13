# Archive: Control-Plane Operating Model v1

- **Status**: Superseded Research Draft

- **Last Updated**: 2026-03-28

- **Scope**: Human + Agents operating system for this repo

- **Non-Normative**: Research draft; SSOT updates required before enforcement

- Related:

  - [`rules/agents/coordination.md`](../../../rules/agents/coordination.md)
  - [`rules/agents/autonomy.md`](../../../rules/agents/autonomy.md)
  - [`docs/guides/reference/autonomous-execution.md`](../../guides/reference/autonomous-execution.md)
  - [`docs/guides/reference/runbook-registry.md`](../../guides/reference/runbook-registry.md)
  - [`docs/guides/reference/runbook-registry.md#runbook-index` (Policy + SSOT Gates)](../../guides/reference/runbook-registry.md#runbook-index)

______________________________________________________________________

## Purpose

Define a single operating model that unifies:

- Human decisions (goal, scope, risk, release)
- Agent execution (plan, implement, validate, commit)
- Policy controls (SSOT, quality gates, safety constraints)
- Evidence and telemetry (events, assumptions, artifacts, metrics)

Target outcome: autonomous-by-default execution with bounded risk
and full traceability.

______________________________________________________________________

## Design Principles

1. Event-first SSOT for runtime state.
1. Policy-profiled autonomy instead of one global behavior.
1. Explicit contracts for tasks, changes, and evidence.
1. Small number of human gates on high-leverage decisions only.
1. Closed feedback loop: sense -> decide -> act -> verify -> learn.

______________________________________________________________________

## Control Plane Architecture

The legacy control-plane model is organized into six planes:

1. Governance Plane: SSOT/ADR/rules/policy profiles.
1. Planning Plane: task intake, decomposition, scoring, dependencies.
1. Orchestration Plane: claim leases, overlap detection, arbitration.
1. Execution Plane: coding, refactor, sync, commit planning/execution.
1. Validation Plane: fast/full/scheduled quality gates.
1. Learning Plane: operational metrics, failure taxonomy, policy tuning.

Current repo assets already cover most of this:

- Coordination + lock model: control-plane (`var/tools/agents/*`)
- Command registry: runbook MCP
- Spec lookup: SSOT MCP
- Automation entrypoints: `agents` CLI + `scripts.run.*`

______________________________________________________________________

## Policy Profiles (Resolve Current Rule Tension)

Define per-mode policy files instead of a single global toggle.

Proposed config layout:

- [`.config/tooling/agents/profiles/interactive.toml`](../../../.config/tooling/agents/profiles/interactive.toml)
- [`.config/tooling/agents/profiles/supervised.toml`](../../../.config/tooling/agents/profiles/supervised.toml)
- [`.config/tooling/agents/profiles/unattended.toml`](../../../.config/tooling/agents/profiles/unattended.toml)

Profile intent:

1. `interactive` (default for local coding)

   - strict scope boundaries
   - no unrelated/untracked auto-include

1. `supervised` (agent executes, human approves commit/release)

   - limited auto-include allowed within declared task scope

1. `unattended` (scheduled automation)

   - auto-include enabled with tight commit budgets
   - mandatory assumption logging and revisit handling

Example knobs (per profile):

- `require_claim`
- `require_clean`
- `auto_include_unrelated`
- `auto_include_untracked`
- `allow_untracked`
- `max_files`
- `max_lines`
- `commit_on_status`
- `pre_commit_commands`
- `push`/`auto_push`

______________________________________________________________________

## Canonical Contracts

### TaskContract

```json
{
  "task_id": "task/<id>",
  "title": "short action title",
  "goal": "business/engineering goal",
  "scope": ["packages/di-effect-core", "rules/agents"],
  "files": ["repo/relative/path.py"],
  "priority": 0,
  "status": "next",
  "acceptance": ["gate A passes", "artifact B generated"],
  "risk_budget": "low|medium|high",
  "owner": "human|agent_id"
}
```

Historical mapping:

- In this draft, `owner` means task-accountable agent identity.
- The current live control-plane contract renamed that field to `responsible_agent_id`.
- Keep `owner` here only as a historical migration trace, not as current SSOT.

### ChangeContract

```json
{
  "task_id": "task/<id>",
  "diff_budget": { "max_files": 40, "max_lines": 800 },
  "test_budget": { "mode": "fast|full", "min_coverage_delta": 0.0 },
  "doc_budget": { "required": true, "ssot_impact": false },
  "rollback_plan": "git revert <sha> or restore path set"
}
```

### EvidenceContract

```json
{
  "tag": "legacy_cp_20260303_x1",
  "assumptions_path": "var/evidence/<tag>/assumptions.json",
  "logs": ["policy.log", "tests.log"],
  "artifacts": ["metrics.json", "summary.txt"],
  "revisit_open": false
}
```

______________________________________________________________________

## Event Schema (Runtime SSOT)

Keep the historical transition log append-only JSONL. Extend it with stable envelope fields.

```json
{
  "event_id": "uuid-v7",
  "ts": "2026-03-03T08:30:00Z",
  "trace_id": "agentic-<session-id>",
  "actor": {
    "kind": "human|agent|system",
    "id": "codex-a1",
    "provider": "codex",
    "model": "gpt-5-codex"
  },
  "type": "task.add|claim|validate.fast|commit.plan|commit.execute|release|assumption.log",
  "task_id": "task/<id>",
  "payload": {},
  "result": "ok|warn|error",
  "policy_profile": "interactive|supervised|unattended"
}
```

Required event families:

1. Intake: `task.add`, `task.update`, `task.split`, `task.cancel`.
1. Ownership: `claim`, `touch`, `takeover`, `release`.
1. Execution: `plan.generated`, `impl.started`, `impl.completed`.
1. Validation: `validate.fast`, `validate.full`, `validate.scheduled`.
1. Git: `commit.plan`, `commit.execute`, `push`, `merge`.
1. Evidence: `assumption.log`, `artifact.write`, `revisit.flag`.
1. Control: `policy.override`, `gate.blocked`, `manual.approval`.

______________________________________________________________________

## State Machine

Canonical states:

1. `intake`
1. `ready`
1. `claimed`
1. `implementing`
1. `validating`
1. `review_required`
1. `committable`
1. `merged`
1. `learned`
1. `blocked`

Transition rules:

- `ready -> claimed`: requires active lease and non-overlap.
- `implementing -> validating`: code delta detected or explicit check request.
- `validating -> review_required`: high-risk diff or policy/profile gate.
- `validating -> committable`: all required gates pass.
- `committable -> merged`: human release gate approval.
- Any state -> `blocked`: unresolved revisit, policy conflict, or missing scope.

______________________________________________________________________

## Human Gates (Only Three)

1. Scope Gate

   - Trigger: unclear ownership/scope/API impact.
   - Output: approved TaskContract with scope lock.

1. Architecture/API Gate

   - Trigger: public API or ADR-impacting change.
   - Output: ADR/SSOT alignment decision.

1. Release Gate

   - Trigger: merge/push to protected branch.
   - Output: explicit go/no-go with rollback handle.

All other steps default to autonomous execution under selected profile.

______________________________________________________________________

## Command Protocol (Mapped to Existing Tooling)

Operator-facing protocol (logical):

1. Intake: register task contract.
1. Assign: claim and sync files.
1. Execute: implement and run fast validation.
1. Verify: run policy/test/doc gates.
1. Commit: plan -> (optional) execute.
1. Release: update state and emit evidence summary.

Concrete mapping (current repo):

1. `python -m di_effect_cli.agents.cli task add <task_id> "<title>" --scope <scope>`
   `--goal "<goal>" --acceptance "<criterion-1>" --acceptance "<criterion-2>"`
   `--risk-budget <low|medium|high> --owner <agent_id>`
1. `python -m di_effect_cli.agents.cli claim <task_id> --sync-files`
1. `python -m scripts.run.run_policy --mode fast`
1. `python -m scripts.run.run_changed_tests --fast`
1. `python -m scripts.run.run_doc_checks_fast`
1. `python -m di_effect_cli.agents.cli commit --plan --json`
1. `python -m di_effect_cli.agents.cli commit --json`
1. `python -m di_effect_cli.agents.cli release <task_id> --status done`

Current live contract note:

- `--owner <agent_id>` is legacy control-plane syntax retained here for traceability.
- Current live CLI guidance prefers `--responsible-agent-id <agent_id>`.

For unattended cycles:

1. `python -m di_effect_cli.agents.cli autopilot --json-lines`
   `--git-config <profile>`
1. `python -m scripts.maintenance.autonomous_evolve --profile daily`
   `--evidence-tag <tag> --fail-on-revisit`
1. `python -m scripts.maintenance.summarize_assumptions --path var/evidence`
   `--fail-on-revisit`

______________________________________________________________________

## Supervisor Loop (Reference Algorithm)

Per cycle:

1. Sense: read task board, claims, git diff, last validation status.
1. Decide: pick next task via score profile and overlap constraints.
1. Act: claim -> sync files -> implement batch -> run fast checks.
1. Verify: run required gates by policy profile and risk class.
1. Learn: append events, summarize assumptions, update metrics.

Hard stops:

- profile/rule contradiction
- API/ADR impact without gate approval
- revisit flag unresolved under unattended profile

______________________________________________________________________

## Metrics and SLOs

Delivery metrics:

- Lead time (ready -> merged)
- Throughput (tasks/week)
- Rework rate (reopened tasks)

Safety metrics:

- Gate failure rate
- Rollback rate
- Policy override frequency

Autonomy metrics:

- Human interrupts per task
- Auto-commit plan acceptance rate
- Revisit backlog count and age

______________________________________________________________________

## Migration Plan (90 Days)

Phase 0 (Week 1-2):

- Introduce policy profiles and remove conflicting defaults.
- Publish contract templates for task/change/evidence.

Phase 1 (Week 3-4):

- Enforce state machine transitions in control-plane command handlers.
- Add mandatory `policy_profile` and `trace_id` in events.

Phase 2 (Week 5-8):

- Run `watch/autopilot` in supervised mode for selected scope.
- Add commit-plan-first policy for all agent commits.

Phase 3 (Week 9-10):

- Enable unattended mode for low-risk maintenance lanes.
- Gate on `fail-on-revisit`.

Phase 4 (Week 11-12):

- Add learning loop dashboard from the historical transition log.
- Tune score and policy thresholds from observed data.

______________________________________________________________________

## Definition of Done for Legacy Control-Plane v1

1. No contradictory autonomy rules across docs/config.
1. All agent runs carry contract + trace_id + evidence tag.
1. All commits pass through `commit --plan` stage.
1. Human approvals only at the three defined gates.
1. Weekly metrics report generated from event stream.

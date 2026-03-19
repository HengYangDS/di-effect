# Control-Plane Command Reference

## Session Bootstrap

```bash
# Optional: keep identity stable
export AGENT_ID=codex-local

# Initialize control-plane state
python -m di_effect_cli.agents.cli init

# Check health
python -m di_effect_cli.agents.cli doctor
python -m di_effect_cli.agents.cli status
```

PowerShell equivalent for the identity variable:
`$env:AGENT_ID = "codex-local"`

---

## Task Lifecycle

```bash
# Add task
python -m di_effect_cli.agents.cli task add task-123 "Implement package update" --priority 2

# Claim task
python -m di_effect_cli.agents.cli claim task-123

# Add progress note
python -m di_effect_cli.agents.cli note "Started implementation" --task task-123

# Keep claim alive (long runs)
python -m di_effect_cli.agents.cli touch task-123

# Release task
python -m di_effect_cli.agents.cli release task-123 --status done
```

---

## Focus and Automation

```bash
# Recommend next task
python -m di_effect_cli.agents.cli focus --explain

# Auto-claim suggested task
python -m di_effect_cli.agents.cli focus --claim

# Run autopilot loop
python -m di_effect_cli.agents.cli autopilot --json-lines
```

---

## Commit Guardrails

```bash
# Plan commit only
python -m di_effect_cli.agents.cli commit --plan --json

# Execute commit
python -m di_effect_cli.agents.cli commit --json
```

---

## Operational Notes

- Treat `var/tools/agents/events.log` as append-only control-plane event history.
- Keep only one active claim unless workload policy requires otherwise.
- Prefer `commit --plan` before `commit` to avoid guardrail surprises.

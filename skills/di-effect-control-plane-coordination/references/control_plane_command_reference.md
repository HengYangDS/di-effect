# Control-Plane Command Reference

---

## Session Bootstrap

```bash
# Keep identity stable (required for claim/autopilot workflows)
export AGENT_ID=agent-local

# Initialize control-plane state
python -m di_effect_cli.agents.cli --agent "$AGENT_ID" init

# Check health
python -m di_effect_cli.agents.cli --agent "$AGENT_ID" doctor
python -m di_effect_cli.agents.cli --agent "$AGENT_ID" status
```

PowerShell equivalent for the identity variable:
`$env:AGENT_ID = "agent-local"`

---

## Task Lifecycle

```bash
# Add task
python -m di_effect_cli.agents.cli --agent "$AGENT_ID" task add task-123 "Implement package update" --priority 2

# Claim task
python -m di_effect_cli.agents.cli --agent "$AGENT_ID" claim task-123

# Add progress note
python -m di_effect_cli.agents.cli --agent "$AGENT_ID" note "Started implementation" --task task-123

# Keep claim alive (long runs)
python -m di_effect_cli.agents.cli --agent "$AGENT_ID" touch task-123

# Release task
python -m di_effect_cli.agents.cli --agent "$AGENT_ID" release task-123 --status done
```

---

## Focus and Automation

```bash
# Recommend next task
python -m di_effect_cli.agents.cli --agent "$AGENT_ID" focus --explain

# Auto-claim suggested task
python -m di_effect_cli.agents.cli --agent "$AGENT_ID" focus --claim

# Run autopilot loop
python -m di_effect_cli.agents.cli --agent "$AGENT_ID" autopilot --json-lines
```

---

## Commit Guardrails

```bash
# Plan commit only
python -m di_effect_cli.agents.cli --agent "$AGENT_ID" commit --plan --json

# Execute commit
python -m di_effect_cli.agents.cli --agent "$AGENT_ID" commit --json
```

---

## Operational Notes

- Treat `var/tools/agents/events.log` as append-only control-plane event history.
- Keep only one active claim unless workload policy requires otherwise.
- Prefer `commit --plan` before `commit` to avoid guardrail surprises.

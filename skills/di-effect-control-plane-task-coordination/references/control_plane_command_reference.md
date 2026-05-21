# Control-Plane Command Reference

---

## Session Bootstrap

```bash
# Keep identity stable (required for lease/autopilot workflows)
export AGENT_ID=agent-local

# Initialize control-plane state
di-effect control-plane --agent "$AGENT_ID" init

# Check health
di-effect control-plane --agent "$AGENT_ID" doctor
di-effect control-plane --agent "$AGENT_ID" status
```

PowerShell equivalent for the identity variable: `$env:AGENT_ID = "agent-local"`

---

## Task Lifecycle

```bash
# Add task
di-effect control-plane --agent "$AGENT_ID" task add task-123 "Implement package update" --priority 2

# Acquire task lease
di-effect control-plane --agent "$AGENT_ID" lease-acquire task-123

# Add progress note
di-effect control-plane --agent "$AGENT_ID" note "Started implementation" --task task-123

# Keep lease alive (long runs)
di-effect control-plane --agent "$AGENT_ID" touch task-123

# Release task lease
di-effect control-plane --agent "$AGENT_ID" lease-release task-123 --status done
```

---

## Focus and Automation

```bash
# Recommend next task
di-effect control-plane --agent "$AGENT_ID" focus --explain

# Auto-lease suggested task
di-effect control-plane --agent "$AGENT_ID" focus --lease

# Run one bounded autopilot cycle
di-effect control-plane --agent "$AGENT_ID" autopilot --max-cycles 1 --max-leases 1 --json-lines
```

---

## Commit Guardrails

```bash
# Plan commit only
di-effect control-plane --agent "$AGENT_ID" commit --plan --json

# Execute commit
di-effect control-plane --agent "$AGENT_ID" commit --json
```

---

## Operational Notes

- Treat `var/tools/control_plane/events.log` as append-only control-plane event history.
- Keep only one active lease unless workload policy requires otherwise.
- Keep `autopilot` bounded with `--max-cycles` unless the user explicitly asks for a persistent
  control loop.
- Prefer `commit --plan` before `commit` to avoid guardrail surprises.

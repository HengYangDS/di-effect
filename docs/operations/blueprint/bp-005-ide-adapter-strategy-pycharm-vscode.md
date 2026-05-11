---
Status: stable
Date: 2026-04-14
---

# IDE Interaction Plane Adaptation Strategy (PyCharm / VS Code / Others)

- **Status**: Active
- **Last Updated**: 2026-03-21

## Conclusion First

In the intended end state, `PyCharm + AI Assistant` remains the primary interaction plane, and
`VS Code` remains the parallel adaptation plane.

This dedicated rollout track has already been removed from the active blueprint input and no longer
runs as a separate execution stream.

There is only one premise: The IDE is an interaction plane, not the control-plane source of truth.

---

## Unified Principles

1. Task-lifecycle truth lives only in `ControlPlanePort` (`control_plane` authority with GitLab
   projection).
1. Specification truth lives only in the `Spec Plane` (native OpenSpec directories plus official CLI
   semantics).
1. Critical execution truth lives only in the `Runtime Plane` (Docker-first gate-critical paths).
1. The IDE triggers interaction only; it must not write through bypass paths.
1. Any IDE may be replaced without changing the main script chain or governance gates.

Migration-mode binding rules:

1. In `Mode-S` (single worktree, pseudo-multi-agent), the IDE mainly carries high-frequency
   interaction and evidence backfill.
1. In `Mode-P` (multiple worktrees, true multi-agent), the IDE mainly provides parallel execution
   entrypoints while lifecycle consistency still depends on the same `ControlPlanePort`.
1. Both modes share the same `di-effect` command surface and the same gates; duplicating
   implementation by mode is forbidden.

---

## Target Capabilities and Minimum Contract

Each IDE adapter must provide at least the following:

1. File and project read/write access, constrained by repository rules.
1. Terminal command execution through the repository command plane, not private bypasses.
1. MCP profile selection and connection, or an equivalent capability bridge.
1. Structured evidence backfill, including issue links, artifact paths, and checkpoint / handoff
   entries.
1. Recoverability after failure so a session can resume from a checkpoint.

Suggested unified contract surface:

```text
IDEAdapterPort
  - open_project_context()
  - run_repo_command()
  - run_mcp_profile()
  - collect_evidence()
  - push_handoff()
```

OpenSpec invocation constraints for IDE scenarios:

1. `CLI-first`: the IDE should trigger the official `di-effect` CLI first.
1. `Slash/MCP as bridge`: slash commands (`/opsx:*`) and MCP commands are interaction bridges, not
   new specification semantics.
1. If an IDE cannot support slash commands or the model capability is insufficient, it must fall
   back to the CLI path instead of duplicating implementation.

---

## Support Matrix (Current)

| Platform                   | Role        | Recommended Mode                    | Support Strategy                       | Primary Risk                       | Mitigation                                       |
| -------------------------- | ----------- | ----------------------------------- | -------------------------------------- | ---------------------------------- | ------------------------------------------------ |
| PyCharm + AI Assistant     | Primary     | Start with Mode-S, grow into Mode-P | MCP + `di-effect` command plane        | IDE feature changes drift behavior | Freeze the adapter contract and regression set   |
| VS Code                    | First tier  | Mode-S and Mode-P                   | Extension bridge to MCP + `di-effect`  | Wide plugin variance               | Keep a strict pass/fail capability matrix        |
| Cursor / Windsurf / others | Second tier | Mode-S first, then Mode-P           | Minimum-port adaptation + CLI fallback | Vendor-private automation bypasses | Forbid bypassing control-plane and runtime gates |
| CLI-only                   | Baseline    | Covers both modes                   | Execute the standard command chain     | Weaker interaction ergonomics      | Ensure `di-effect` covers every critical flow    |

---

## Reference Architecture (IDE-Agnostic)

```text
IDE Client (PyCharm / VS Code / Others)
  -> IDE Adapter
    -> MCP Profile / Tool Bridge
      -> `di-effect` Command Plane
        -> ControlPlanePort (control_plane/GitLab projection)
        -> Spec Plane (OpenSpec CLI + repo spec checks)
        -> Runtime Plane (Docker-first)
        -> Doc Governance Plane (DocOS)
```

Constraints:

1. The IDE adapter must not write to the control API directly and bypass `ControlPlanePort`.
1. The IDE adapter must not bypass Docker-first critical gates.
1. The IDE adapter must not create an independent documentation truth surface.

---

## PyCharm + AI Assistant Landing Guidance

1. Keep it as the default primary interaction plane.
1. Require all task-lifecycle commands to flow through the unified `di-effect` command surface.
1. Record the profile, provider, mode, and evidence tag on every execution.

---

## AI Assistant `/` Trigger Path (Now Connected)

Why OpenSpec could not previously be triggered directly from the chat panel with `/`:

1. JetBrains AI Assistant exposes `/` commands from the installed and enabled MCP tool list; it does
   not infer repository scripts automatically.
1. The previous configuration did not expose a dedicated OpenSpec MCP server, so the related `/`
   commands never appeared.

What this iteration connected:

1. Added the `openspec` MCP server.
1. Added the callable tools `openspec`, `spec_bridge_status`, and `spec_toolchain_probe`.
1. Added `openspec` to the default MCP server list.

Local install / refresh commands for PyCharm AI Assistant:

```powershell
di-effect workspace mcp sync-local-clients --profile agentic-memory --ensure-venv
di-effect repo check mcp render --profile agentic-memory
```

If the current session still cannot see the spec tools, check in this order:

1. `di-effect repo check mcp render --profile agentic-memory`
1. `di-effect repo check mcp service-evidence --service openspec --any-age`
1. Enter `/mcp` in the AI Assistant session and confirm that `openspec` exists and exposes
   `openspec`, `spec_bridge_status`, and `spec_toolchain_probe`.
1. If the configuration was just updated, start a new AI Assistant session or restart the IDE.
   Existing sessions usually do not hot-load newly added MCP servers.
1. At this frontend layer the top-level slash surface usually shows only system commands such as
   `/mcp`, `/skills`, and `/status`; specific MCP tools are displayed through the `/mcp` entrypoint.

---

## Generalized Strategy for Other Mainstream IDEs

Do not hard-code the strategy by product. Adapt by capability tier:

1. L1: can run commands and read/write files.
1. L2: can connect to MCP and backfill structured evidence.
1. L3: can recover sessions and perform automated orchestration.

Admission rules:

1. At least L2 is required before an IDE can participate in the daily collaboration main flow.
1. Anything below L2 may assist with editing only and must not perform lifecycle writes.

---

## IDE Adaptation Acceptance Gates

Every IDE adapter must pass the following before launch:

1. `CP-IDE-01`: all control-plane writes go through `ControlPlanePort`.
1. `CP-IDE-02`: switching providers does not change IDE-side business logic.
1. `RT-IDE-01`: no host bypass exists on critical runtime gate paths.
1. `SP-IDE-01`: specifications and documentation references are complete and traceable.
1. `REC-IDE-01`: the current stage and next action can be restored within 10 minutes after an
   interruption.

---

## Relationship to the Main Blueprint

This document is a supplementary IDE adaptation constraint for `02` and `03`:

1. It does not change the target architecture.
1. It ensures that the target architecture can be shared across multiple IDEs.
1. It prevents the repeated pattern of rewriting the workflow whenever the IDE changes.

# Delta for Control Plane Coordination

---

## MODIFIED Requirements

### Requirement: Isolated Worktree Control-Plane Commands Bind to the Current Checkout Root

Control-plane commands MUST resolve the current checkout root from the command working directory for
git operations and relative-path decisions, even if the loaded package came from another checkout.
Shared runtime state under `var/tools/control_plane/` MUST resolve under the primary checkout root
so all linked worktrees observe one board, claim, and handoff surface.

#### Scenario: linked worktree command preserves checkout identity and shared state root

- GIVEN an operator runs `di-effect control-plane ...` from a nested directory inside an isolated
  `git worktree`
- WHEN the control-plane resolves its paths
- THEN it MUST use the linked checkout as the current checkout root
- AND it MUST use the primary checkout as the shared `state_root`
- AND default board, claim, and handoff paths MUST live under `state_root/var/tools/control_plane/`

#### Scenario: runtime override preserves shared state semantics

- GIVEN `CONTROL_PLANE_RUNTIME_DIR` points to an explicit runtime artifact directory
- WHEN the control-plane resolves board, claim, handoff, heartbeat, and lock paths
- THEN those runtime artifacts MUST use `CONTROL_PLANE_RUNTIME_DIR` as their root
- AND Chronicle and checkout/state-root resolution MUST remain bound to the shared repository state
- AND the durable handoff locator MUST remain `handoff_json_ref` rather than one derivation from a
  repo-relative default runtime path

#### Scenario: non-checkout invocation falls back to the canonical installed root

- GIVEN the current working directory is not inside a recognizable repository checkout
- WHEN the control-plane resolves its checkout and state roots
- THEN it MAY fall back to the canonical installed-package checkout root
- AND that fallback MUST preserve existing non-checkout behavior

#### Scenario: task-worktree post-create commands bind to the target checkout runtime

- GIVEN `di-effect repo task-worktree create task/example-fix` creates or reuses a linked task
  worktree from a different checkout
- AND the parent process environment still points `DI_EFFECT_REPO_ROOT`, `PYTHONPATH`, or
  `DI_EFFECT_PYTHON` at the parent checkout
- WHEN post-create control-plane initialization, project-local MCP sync, or optional IDE bootstrap
  commands run for the linked task worktree
- THEN the child command environment MUST bind `DI_EFFECT_REPO_ROOT`, `PYTHONPATH`, and PATH to the
  target worktree
- AND it MUST NOT inherit a current-interpreter binding that forces the target wrapper back to the
  parent checkout
- AND current-checkout activation MUST load command modules from the target worktree

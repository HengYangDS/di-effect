# Proposal: Mechanize Global Execution Capsule

---

## Why

Long-running agentic work has separate compact surfaces on the current-LTS line for coordination
status, transition readiness, extraction corpus extraction corpus accounting, and long-run checkpoints. Those
surfaces are useful individually, but an agent can still lose global vision by following only the
local warning or implementation failure in front of it.

The next continuation surface should combine those facts into one bounded read-only capsule: current
coordination safety, governance readiness, capability readiness, extraction queue pressure, and the
single next action authority. This keeps the hotset small without embedding the full extraction corpus
extraction corpus, readiness payload, OpenSpec history, or chat transcript.

---

## What Changes

In scope:

- Add `di-effect repo autonomy execution-capsule`.
- Combine coordination status, governance readiness, capability readiness, and extraction terminal
  slices into one compact continuation payload.
- Keep the capsule read-only and reference deeper context commands instead of embedding full
  reports.
- Add tests for payload construction, coordination blocking, CLI JSON output, command registration,
  and CLI inventory visibility.

Out of scope:

- Executing proofs, providers, mutation, rollback, branch operations, or worktree closeout.
- Claiming mutation, provider execution, or target backend support.
- Mutating or deleting the archived extraction evidence worktree.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=global-execution-capsule; reuse=extend; change=agentic
  continuation can load one bounded capsule that combines coordination, dual-rail readiness, and
  extraction queue facts without embedding full source reports; facet:consumer=agent,hybrid;
  facet:authority=repo-local

---

## Impact

- Affected command surface:

  - `di-effect repo autonomy execution-capsule`

- Affected package surfaces:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/execution_capsule.py`
  - Path:

    ```text
    packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/extensions/autonomy_runtime.json
    ```

- Interfaces, migrations, or operational risks:

  - The command is read-only and emits summary or JSON.
  - Existing long-run checkpoint, coordination-status, readiness, and extraction corpus commands remain
    canonical deep context surfaces.

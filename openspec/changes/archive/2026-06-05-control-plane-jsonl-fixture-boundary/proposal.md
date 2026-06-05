# Proposal: control-plane-jsonl-fixture-boundary

---

## Why

Control-plane completion-claim tests synthesize Chronicle evidence so local and publication
completion projections can be proven without mutating real runtime state. One fixture writer still
rendered JSONL by composing `json.dumps(...)` with direct `Path.write_text(...)`, which bypassed the
repository JSON/text boundary policy.

The production projection semantics stay unchanged. The fix keeps the proof fixture on the same
canonical JSONL writer surface that governed code and tests already use elsewhere.

---

## What Changes

In scope:

- Route the control-plane task convergence Chronicle fixture through `tests._json` JSONL helpers.
- Keep the focused completion-claim tests proving the same Chronicle evidence behavior.
- Record the fixture boundary as part of the control-plane coordination proof surface.

Out of scope:

- Changing completion-claim readiness semantics.
- Changing Chronicle runtime storage or production JSONL loading.
- Adding a new lifecycle authority.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: subject=completion-claim-chronicle-fixtures; reuse=extend;
  change=control-plane completion-claim tests write synthetic Chronicle evidence through the
  canonical test JSONL boundary; facet:surface=test,policy; facet:consumer=agent

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    tests/unit/di_effect_cli/test_control_plane_task_convergence.py
    ```

- Validation:

  - `di-effect test changed --fast --fallback none`
  - `pytest tests/unit/di_effect_cli/test_control_plane_task_convergence.py`
  - `di-effect policy run --mode local --profile fast-cached --changed-only`

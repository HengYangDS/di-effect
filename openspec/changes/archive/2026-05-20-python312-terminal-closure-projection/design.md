# Design: Python 3.12 Terminal Closure Projection

---

## Decision

Use the existing projection chain as the single authority:

- design-prep slice projection computes `current_lts_terminal`;
- the execution capsule consumes that field before falling back to legacy computed semantics;
- Python 3.12 readiness reports `design-prep-deferred-evidence=cleared` when deferred entry and pack
  counts are both zero.

When the design-prep queue is empty and no deferred pack remains, the capsule emits
`next_action.kind=switch-python312-epoch`. When deferred packs remain, it keeps the existing
`open-python312-epoch-transition` pack action.

---

## Rationale

The prior state conflated two different facts:

- missing evidence: the agent has not yet produced or found the required facts;
- cleared evidence: the queue was reduced to zero and no deferred pack remains.

For long-run autonomy, those must be separate. An empty retained design-prep terminal queue is not a
reason to inspect again; it is evidence that current-LTS absorption has closed and the epoch switch
is the next governed step.

---

## Boundaries

- No compatibility wrapper, alias, or forwarding surface is added.
- The retained design-prep worktree is left locked and untouched.
- Rust hot-path and provider/backend execution remain future proof boundaries, not current runtime
  claims.

---

## Proof Strategy

- Unit tests prove empty retained design-prep queues are terminal.
- Unit tests prove Python 3.12 readiness reports deferred evidence as `cleared` when counts are zero
  and `present` when deferred facts remain.
- Unit tests prove the execution capsule selects `switch-python312-epoch` for an empty terminal
  design-prep queue.
- Focused CLI checks prove the live capsule and epoch readiness summaries now match repository
  state.

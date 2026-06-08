# Design: Proof Delivery Pilot Contract Pack

---

## Context

The terminal architecture separates semantic truth from backend execution. Pants may become a proof
target selector, and Dagger may become a containerized proof delivery handler, but neither should
own
subject identity, proof-selection meaning, transition semantics, or Chronicle facts.

The existing changed-scope proof graph packet already has the correct comparison primitive:
candidate backend closure versus repo-local baseline closure. Phase B extends that primitive into a
small contract pack rather than introducing a second orchestration framework.

---

## Decisions

- Keep the implementation inside
  `di_effect_tooling.repo.runtime.changed_scope.proof_graph.packet` because the pack is still a
  changed-scope proof graph projection.
- Expose `build_proof_delivery_pilot_contract_pack` and
  `validate_proof_delivery_pilot_contract_pack` as the public API.
- Keep the handler membrane row implementation private so the module does not grow a new public
  class family.
- Model the pack with two promotion states:

  - `advisory_promotion_allowed`: true only when proof graph false negatives are zero and delivery
    evidence parity is explicitly proven.
  - `runtime_activation_allowed`: always false in this target-contract phase.

- Treat missing Dagger delivery parity as a blocker even when the Pants proof graph comparison is
  clean.

---

## Non-Claims

- The pack does not execute Pants.
- The pack does not execute Dagger.
- The pack does not replace current repo-local proof commands.
- The pack does not make backend metadata semantic authority.

---

## Verification

- `python -m pytest --no-cov
  tests/unit/di_effect_tooling/repo/runtime/changed_scope/proof_graph/test_packet.py`
- `python -m ruff check
  packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/changed_scope/proof_graph/packet.py
  tests/unit/di_effect_tooling/repo/runtime/changed_scope/proof_graph/test_packet.py`
- `di-effect repo check layout module-layout --changed-only --no-cache`

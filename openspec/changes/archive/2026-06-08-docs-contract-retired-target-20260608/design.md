# Design

---

## Boundary

The docs root contract already declares `Kernel-First Entry`; the document should satisfy that
contract directly. Changing the contract to accept `Start Here` would preserve stale terminology in
the machine policy and leave the root guidance test weaker than the declared document role.

## Planning Target

The planning cutover directory was retired in favor of archived planning records and operations
surfaces. The retired-term active-scope policy therefore points at the current tracked archive index
instead of recreating `docs/planning/cutover/README.md` as a compatibility shell.

## Proof

Focused tests cover the root docs contract and the tracked retired-term policy target set.

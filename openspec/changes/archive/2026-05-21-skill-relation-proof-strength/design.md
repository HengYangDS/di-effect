# Design: Skill Relation Proof Strength

---

## Decisions

- Keep relation authority in `.config/tooling/repo/skill_activation_contracts.toml`.
- Keep proof evidence in `.config/tooling/repo/skill_proofs.yaml`.
- Treat proof strength findings as warnings or scanner opportunities, not hard failures.
- Share proof-strength predicates between skill-scan and skill-proof validation helpers.

---

## Relation Proof Shape

A relation proof is strong enough when the case is owned by the expected primary skill suite and its
acceptance text names the coordination boundary:

- composition: primary owner plus supporting/helper/support relation
- conflict: primary owner plus conflict/exclusion/forbidden route

This keeps the mechanism simple: the contract declares possible routing, and the proof ledger
demonstrates representative behavior without creating a new taxonomy.

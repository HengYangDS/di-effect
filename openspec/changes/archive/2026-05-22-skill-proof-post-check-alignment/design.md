# Design: Align Skill Proof Post-Checks

---

## Decision

Treat activation-contract `post_checks` as the source of truth for command-family closure
obligations. The proof ledger remains the evidence surface: each retained skill suite must cover
registered `di-effect` post-check command families through `closure_validation.validation_commands`.

---

## Shape

- Normalize command strings to registered command-plane families, not full argv strings.
- Accept commands embedded after launcher wrappers such as `run di-effect ...` or environment
  prefixes before `./di-effect`.
- Ignore prose-only post-check entries so the rule does not convert narrative obligations into fake
  command evidence.
- Emit the same missing-command signal through both `skill-proof` and `skill-scan`.

---

## Consequences

This keeps the contract MECE:

- Activation contract owns required closure command families.
- Proof ledger owns evidence that those families are covered.
- Command-plane registry owns what counts as a registered command family.

The gate is intentionally static and does not execute validation commands.

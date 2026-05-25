# Design: Skill Evidence Name Normalization

---

## Decision

Normalize evidence skill names after extraction and before unknown-skill row aggregation.

The scanner keeps extraction simple:

- `$di-effect-*` and `$openspec-*` tokens remain direct canonical invocations.
- Explicit `missing skill: <name>` and Chinese equivalents still provide the bounded non-token
  discovery path.

Then the scanner applies local portfolio context:

1. If `<name>` already exists, keep it.
1. If `di-effect-<name>` or `openspec-<name>` exists, use the existing canonical skill name.
1. If the active portfolio has no bare skill names and has repository-specific `di-effect-*` skills,
   prefix bare unknown candidates with `di-effect-`.
1. Otherwise keep `<name>`.

---

## Rationale

This is narrower than fuzzy natural-language discovery. It only handles explicit skill evidence and
uses existing portfolio shape as the authority. It avoids creating new skills from prose while
preventing false candidates caused by shorthand.

---

## Validation

- Focused evidence-mining tests for known shorthand and bare unknown repo-skill candidates.
- `skill-scan --check` and `skill-proof --check --fail-on-findings`.
- OpenSpec validation, archive-layout, live-spec-diff, and spec-deltas.
- Changed-scope policy.

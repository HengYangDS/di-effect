# Design: Guidelines Taxonomy Restructure

---

## Decision

Use `.config/tooling/repo/agent_guide_contract.toml` as the single taxonomy owner and make the
filesystem match it:

| Category  | Physical Root                                                     | Meaning                                  |
| --------- | ----------------------------------------------------------------- | ---------------------------------------- |
| Decision  | `rules/guidelines/decision/`                                      | Small decision surfaces loaded by route. |
| Reference | `rules/guidelines/reference/`                                     | Lookup maps, examples, matrices.         |
| Metadata  | `rules/guidelines/metadata/`                                      | Markdown metadata authoring contract.    |
| Index     | [rules/guidelines/README.md](../../../rules/guidelines/README.md) | Generated taxonomy index.                |
| Entry     | [rules/guidelines.md](../../../rules/guidelines.md)               | Human activation route.                  |

The guide contract check already owns taxonomy classification, route MECE checks, reference marker
validation, line limits, and bundle order. Extending that checker is the smallest owner-preserving
mechanism.

---

## Boundaries

- Do not add redirect files or compatibility docs for moved guideline paths.
- Do not move unrelated ADR/data-platform appendix documents; this change is only about the
  guidelines taxonomy.
- Do not add a second rules engine. The agent guide contract policy remains the policy owner.
- Generated blocks must continue to render from policy data, not hand-maintained tables.

---

## Validation

- Focused tests cover policy loading, auto-block rendering, guideline physical taxonomy drift, and
  legacy underscore/appendices paths.
- `di-effect control-plane check guide` proves the active rules/guidelines surfaces match the
  policy.
- `di-effect docs auto-blocks --check`, `di-effect docs bundle-guidelines --check`, docs fast, and
  changed-scope policy prove generated and documentation surfaces are aligned.

# Design: Rules Contract Classification Closure

---

## Context

`agent_guide_contract.toml` is already the SSOT for rule surface contracts. It declares:

- base entrypoints validated directly by the guide checker;
- concrete `rule_surfaces` for major operating guides;
- `rule_contracts.path_globs` for guideline and appendix rules.

The checker applies universal heading and duplicate-heading rules to every `rules/**/*.md` file, but
classification-specific `Contract` and marker checks only run when a file appears in one of the
policy categories.

---

## Decision

Add a classification closure check to `di-effect control-plane check guide`.

The check derives the allowed set from existing policy inputs:

- base rule entrypoints already owned by the checker;
- `rule_surfaces[*].path`;
- paths matched by `rule_contracts.path_globs`.

Any live Markdown file under `rules/` that is not in one of those categories becomes a guide
contract issue. This makes the existing policy a closed classification boundary without introducing
a new registry or prose-only convention.

---

## Alternatives

- Add another TOML allowlist: rejected because the existing policy already owns the classification.
- Expand `rule_contracts.path_globs` to `rules/**/*.md`: rejected because it would collapse distinct
  top-level rule surfaces and guideline appendices into one broad category.
- Leave the state implicit: rejected because it allows unclassified rule growth.

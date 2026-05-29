# Design: Rules Contract Classification MECE

---

## Context

`agent_guide_contract.toml` now provides the closed classification surface for live rules Markdown:

- base entrypoints owned directly by the guide checker;
- declared `rule_surfaces`;
- `rule_contracts.path_globs`.

The live policy still duplicates `rules/agents/agents.md` between the base guide entrypoint and
`rule_surfaces`.

---

## Decision

Make classification both closed and disjoint.

The checker will derive category memberships from the existing policy and report any live rules
document with more than one membership. `rules/agents/agents.md` remains a base entrypoint and
receives the same `Contract` section marker validation through `_base_document_contracts`.

The policy removes the duplicate `rule_surface` row for `rules/agents/agents.md`; no new policy
table is introduced.

---

## Alternatives

- Keep the overlap as a special case: rejected because it weakens the MECE rule and complicates
  future policy edits.
- Move `rules/agents/agents.md` out of the base entrypoint: rejected because the checker already
  treats it as a primary agent guide entrypoint with extra target checks.
- Add an overlap allowlist: rejected as unnecessary entity growth.

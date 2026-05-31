# Design: Agent Rules Taxonomy Restructure

## Boundary

Reuse `.config/tooling/repo/agent_guide_contract.toml` as the single owner. Do not add a second
rules registry, compatibility redirect document, or deprecated wrapper path.

The stable agent entrypoint remains `rules/agents/agents.md`. Supporting rule documents move to
category directories:

- `rules/agents/protocol/` owns execution/autonomy/coordination protocol rules.
- `rules/agents/directives/` owns active directive rule projection and triage.

## Mechanism

1. Add `[agent_rules_taxonomy]` with entrypoint, protocol, directive, and role rows.
1. Add a guide-check taxonomy validator that:

   - finds live `rules/agents/**.md` files;
   - rejects unclassified or multiply classified agent rule documents;
   - rejects protocol documents outside `rules/agents/protocol/`;
   - rejects directive documents outside `rules/agents/directives/`;
   - rejects unexpected support Markdown directly under `rules/agents/`.

1. Add a docs auto-block for the taxonomy table rendered from the same owner.
1. Update existing rule surface contracts to the moved paths.
1. Update directive governance code to read the new active directive Markdown surface.

## Rejected Alternatives

- **Keep flat paths and only rewrite prose.** This leaves the same failure mode: future drift is
  discoverable only by reading prose.
- **Add redirect Markdown files at old paths.** That preserves two live surfaces and violates the
  no-forwarding/no-caller-preservation rule.
- **Move `rules/agents/agents.md`.** The entrypoint itself is intentionally stable and should not
  become a compatibility concern.

## Proof

Run focused tests for guide contract, auto-block rendering, directive projections, then full
changed-scope docs/OpenSpec/skill/policy gates. After archive, rerun the same closure gates before
commit.

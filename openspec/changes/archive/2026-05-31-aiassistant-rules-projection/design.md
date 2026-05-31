# Design: AI Assistant Rules Projection Closure

## Boundary

Reuse `.config/tooling/repo/agent_guide_contract.toml` as the single owner. `.aiassistant/rules`
remains an optional host projection for JetBrains AI Assistant and must not become canonical repo
truth.

Do not add compatibility redirect files, wrapper registries, or parallel rule sources.

## Mechanism

1. Add `[aiassistant_rules_taxonomy]` with four MECE categories:

   - `index`: `.aiassistant/rules/README.md`
   - `baseline`: `.aiassistant/rules/repo-baseline.md`
   - `review`: `.aiassistant/rules/self-review.md`
   - `scoped`: path-pattern adapters such as Python, docs, OpenSpec, and MCP rules

1. Bind the taxonomy through the existing guide-contract policy loader.
1. Add a guide checker that:

   - finds live `.aiassistant/rules/*.md` files;
   - rejects missing, unclassified, or multiply classified files;
   - requires YAML frontmatter with `apply: always`;
   - requires thin-adapter wording and canonical `AGENTS.md` linkage;
   - rejects claims that `.aiassistant` is canonical truth;
   - rejects retired Python 3.6 compatibility guidance;
   - applies category-specific line budgets.

1. Add a docs auto-block renderer so `.aiassistant/rules/README.md` gets its role map from the same
   taxonomy owner.
1. Replace the stale Python compatibility sentence with the active Python 3.12 floor.

## Rejected Alternatives

- **Only edit the stale sentence.** That fixes one instance but leaves the same future drift path.
- **Promote `.aiassistant` into canonical rules.** Host-specific wrapper roots are optional
  consumers, not repo truth.
- **Create a new rules registry for host wrappers.** That duplicates the existing guide-contract
  owner and violates DRY.

## Proof

Run focused tests for guide policy loading, AI Assistant taxonomy checking, and docs auto-block
rendering, then run guide, docs, OpenSpec, skill, and changed-scope policy gates before archive and
again after archive.

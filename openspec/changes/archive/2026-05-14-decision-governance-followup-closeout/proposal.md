# Proposal: Decision Governance Follow-up Closeout

---

## Why

The ADR/DEC governance loop already had shared frontmatter, semantic ledgers, generated indexes, and
a decision update command. The remaining weak points were operational: operators could forget
default version-guard base selection after commit, README navigation had no generated family
summary, the generated graph did not expose edge inventory, closeout did not summarize ADR/DEC risk,
and stale lease takeover needed to prove that writer isolation never means killing local processes.

## What Changes

- Make `decision-version-guard` default to an `AUTO` base that checks worktree diffs first and the
  latest local commit second.
- Generate ADR/DEC README family-summary tables while keeping primary-record tables in indexes.
- Add explicit relationship-type summary and inventory to the decision knowledge graph.
- Report ADR/DEC decision-surface counts, ledger events, and risk labels during local task closeout.
- Mechanize stale lease takeover as evidence-bearing lease replacement, not process termination.

## Capabilities

### Modified Capabilities

- `document-lifecycle`: subject=decision-record-governance-followup; reuse=extend; change=ADR and
  DEC generated navigation, version guard base selection, graph edge audit, and local closeout risk
  reporting MUST make decision state auditable before and after local closeout;
  facet:lifecycle=validation,artifact,closeout; facet:surface=docs,cli; facet:authority=repo-local
- `control-plane-coordination`: subject=stale-lease-takeover; reuse=extend; change=lease takeover
  MUST record previous-owner evidence and MUST NOT terminate local processes;
  facet:lifecycle=runtime,coordination; facet:surface=cli,state; facet:authority=repo-local

## Evidence Plan

- Focused unit tests for lease takeover guardrails, decision version guard AUTO base, decision
  artifacts, graph edge audit, and task-closeout decision summaries.
- ADR/DEC metadata, code-link, integrity, version-guard, artifact, symmetry, registry, and toctree
  checks.
- OpenSpec archive/spec validation and generated artifact checks before local closeout.

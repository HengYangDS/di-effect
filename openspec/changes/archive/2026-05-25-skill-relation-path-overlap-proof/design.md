# Design: Skill Relation Path Overlap Proof

---

## Decision

Extend skill relation coverage priority so a declared `may_coactivate` relation is recommended when
the two skill contracts have overlapping activation `path_globs`.

This is not a second routing source. The activation contract remains the SSOT for declared
relations. The proof report only interprets that contract and asks for proof when a same-path
activation pair can occur.

## Path Overlap Semantics

The first implementation intentionally stays conservative:

- exact path/glob equality overlaps;
- a `/**` subtree glob overlaps with a child path or child subtree glob;
- path-boundary prefixes count only at segment boundaries;
- empty or missing path globs do not create recommendations.

This covers current contract shapes such as `packages/**` with
`packages/di-effect-tooling/src/.../**`, `rules/**` with `rules/lint/...`, and `.config/**` with
`.config/ci/**` without introducing a full glob algebra.

## Closure Strategy

After enabling the recommendation, add composition proof cases for the existing declared relations
that become recommended because they share activation paths:

- control-plane task coordination with code-change implementation;
- control-plane task coordination with knowledge-surface governance;
- control-plane task coordination with MCP profile projection;
- MCP profile projection with code-change implementation;
- quality-gate triage with knowledge-surface governance.

The proof cases decide primary ownership from the subject, not from filesystem location alone.

## Validation

- Focused relation-coverage tests.
- `skill-proof --check --fail-on-findings`.
- `skill-scan --check`.
- OpenSpec validation and spec-delta checks.
- Changed-scope policy.

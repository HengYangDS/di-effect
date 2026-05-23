# Design: Harden Strict Audit Cache Scope

---

## Context

Strict-audit execution already has two cache layers: full content fingerprints and cheaper
repo-state summaries. The expensive observed path is Vale inside `strict-audits`; it can take over a
minute when cache misses.

The repo-state shortcut uses coarse globs (`**/*.md`) for Markdown modes. That contradicts the
strict-audit command contract, whose scope comes from `QUALITY_STRICT_MARKDOWN_SCOPE` and
`QUALITY_STRICT_VALE_SCOPE`.

---

## Goals / Non-Goals

**Goals:**

- Align strict-audit repo-state invalidation with the same scope constants used by strict-audit
  command execution.
- Keep unrelated `skills/**/*.md` edits from invalidating Vale, markdownlint, or mdformat cache
  entries when those files are outside strict-audit scope.
- Preserve true invalidation for configured docs, rules, examples, OpenSpec changes, README, Python
  strict scope, configs, and external tools.

**Non-Goals:**

- Replace lint/type tools.
- Weaken strict-audit command coverage.
- Introduce a second cache registry or duplicate scope policy.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Active change artifacts under `openspec/changes/harden-strict-audit-cache-scope/`.
  - `proof-baseline` as the live owner for policy proof behavior.

- Repo-local extensions retained:

  - `di-effect repo check quality strict-audits` and policy preflight cache probes.
  - Repo-local strict audit scope constants loaded from tracked lint-gate policy.

- Rejected parallel workflow:

  - A separate Vale-only cache scope table is rejected because the configured strict-audit scope
    constants already own the command inputs.

---

## Decisions

- Derive repo-state cache globs from configured strict-audit scopes instead of using broad
  repository-wide fallback globs.
- Treat `markdownlint` and `mdformat` as governed by `QUALITY_STRICT_MARKDOWN_SCOPE`.
- Treat `vale` as governed by `QUALITY_STRICT_VALE_SCOPE`.
- Treat `ruff` as governed by `QUALITY_STRICT_RUFF_SCOPE` and Python suffixes.
- Keep runtime fingerprints for configs, dependency locks, and tool executables unchanged.

---

## Risks / Trade-offs

- Risk: a malformed future scope selector could produce an overly narrow cache invalidation set.
  Mitigation: keep command execution and cache scope derived from the same tracked constants and add
  tests for path projection.
- Risk: existing cache entries from broader scope may not match newly computed scope. Mitigation:
  the next successful strict-audit run refreshes cache entries under the new repo-state contract.

---

## Migration Plan

- Patch strict-audit cache scope derivation.
- Add focused regression tests.
- Run strict-audit cache-hit smoke checks and changed-scope policy gates.

---

## Open Questions

- None.

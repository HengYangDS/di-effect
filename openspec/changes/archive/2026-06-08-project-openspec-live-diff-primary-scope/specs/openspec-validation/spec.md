# Delta: OpenSpec Live Diff Primary Scope

---

## MODIFIED Requirements

### Requirement: Live Spec Diff Guards Scenario Retention

Repo-local OpenSpec validation MUST keep primary `dev` live-spec-diff checks bounded to local
working-tree changes while preserving task branch range checks.

#### Scenario: primary dev live-spec-diff excludes upstream history

- GIVEN `di-effect repo openspec check live-spec-diff` runs from the primary `dev` checkout
- WHEN `dev` is ahead of its upstream
- THEN the guard MUST NOT use the upstream range as its live spec diff base
- AND it MUST still inspect staged, unstaged, and untracked OpenSpec files

#### Scenario: task branches retain dev base range

- GIVEN `di-effect repo openspec check live-spec-diff` runs from a `task/*` branch without an
  upstream
- WHEN the guard resolves its live spec diff base
- THEN it MUST use `dev` as the comparison base

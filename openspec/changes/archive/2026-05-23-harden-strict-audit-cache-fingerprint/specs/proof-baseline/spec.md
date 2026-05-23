# Delta for proof-baseline

---

## ADDED Requirements

### Requirement: Strict Audit Cache Fingerprints Are Worktree Portable

Strict-audit cache fingerprints for repository-owned inputs MUST be stable across linked worktrees
when file content, selected modes, configs, scopes, and external tool tokens are unchanged.

#### Scenario: identical worktrees share a strict-audit cache fingerprint

- GIVEN a primary checkout and a linked task worktree contain identical strict-audit config and
  governed files
- AND those files have different absolute paths or filesystem mtimes
- WHEN strict-audit cache fingerprints are computed for the same selected mode set
- THEN the fingerprints MUST match

#### Scenario: governed content changes invalidate the cache

- GIVEN a strict-audit cache fingerprint was computed for a governed Markdown or Python file
- WHEN that governed file's content changes
- THEN the strict-audit fingerprint MUST change

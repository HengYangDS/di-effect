# Delta for proof-baseline

---

## ADDED Requirements

### Requirement: Agent Directive Cache Fingerprints

Agent-directive cache fingerprints MUST represent governed directive inputs with repository-relative
content and existence signals, and MUST exclude runtime cache artifacts.

#### Scenario: runtime cache directories do not invalidate agent directives

- GIVEN a clean agent-directive fingerprint has been computed
- WHEN Python runtime cache directories such as `__pycache__` appear under directive import-scan
  roots
- THEN the agent-directive fingerprint MUST remain unchanged

#### Scenario: identical worktree content has the same fingerprint

- GIVEN two linked worktrees contain identical agent directive inputs
- WHEN their agent-directive fingerprints are computed
- THEN the fingerprints MUST match

#### Scenario: governed directive input changes still invalidate cache

- GIVEN a clean agent-directive cache entry exists
- WHEN a governed directive JSON, rules projection, command registry file, import-scan Python
  source, or governed deleted path changes
- THEN the agent-directive fingerprint MUST change

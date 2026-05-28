# Delta for Proof Lane Execution

---

## MODIFIED Requirements

### Requirement: Pre-Push Strict Quality Audits Block Branch Publication

Protected branch publication proof lanes MUST run strict quality audits before remote ref mutation
and MUST leave the remote unchanged when strict audit failures remain.

#### Scenario: strict audit evidence is clean before retry

- GIVEN a prior branch publication was blocked by strict quality audit failures
- AND the operator fixes the local code, test, and generated-artifact surfaces named by those
  diagnostics
- WHEN `di-effect repo check quality strict-audits --no-cache --continue-on-failure` passes
- THEN the next publication attempt MAY proceed to the remaining pre-push gates
- AND the retry MUST NOT rely on a Ruff exception or skipped strict-audit lane for a fixable code
  diagnostic

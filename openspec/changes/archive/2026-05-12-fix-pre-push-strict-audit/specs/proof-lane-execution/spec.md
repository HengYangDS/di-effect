# Delta for Proof Lane Execution

---

## ADDED Requirements

### Requirement: Pre-Push Strict Quality Audits Block Branch Publication

Protected branch publication proof lanes MUST run strict quality audits before remote ref mutation
and MUST leave the remote unchanged when strict audit failures remain.

#### Scenario: strict audit fails before remote mutation

- GIVEN a local branch publication targets `dev` or `master`
- AND the strict quality audit reports Ruff, Markdown, mdformat, or Vale failures
- WHEN the pre-push proof lane runs
- THEN the push MUST fail before updating the remote ref
- AND the failure output MUST identify the strict audit mode and actionable diagnostics

#### Scenario: strict audit evidence is clean before retry

- GIVEN a prior branch publication was blocked by strict quality audit failures
- AND the operator fixes the local code, test, and generated-artifact surfaces
- WHEN `di-effect repo check quality strict-audits --no-cache --continue-on-failure` passes
- THEN the next publication attempt MAY proceed to the remaining pre-push gates

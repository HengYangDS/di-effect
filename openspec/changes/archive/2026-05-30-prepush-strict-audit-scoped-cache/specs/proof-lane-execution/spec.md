## ADDED Requirements

### Requirement: Pre-Push Full Policy Uses Proof-Preserving Cache Reuse

Pre-push full-policy execution MUST preserve full-policy trigger strength while allowing expensive
strict-audit modes to reuse prior clean cache evidence for unchanged scoped files.

#### Scenario: strict audit modes reuse clean mode cache for changed scoped files

- GIVEN full-policy pre-push runs with strict-audit cache enabled
- AND a previous clean strict-audit mode cache exists for ruff, ruff-advisory, markdownlint,
  mdformat, or Vale
- AND runtime/config state for that mode is unchanged
- AND git can enumerate changed files between the cached HEAD and current HEAD inside that mode's
  governed scope
- WHEN the strict-audit command evaluates the mode
- THEN it MUST rerun that mode only for the changed governed files
- AND it MUST keep the previous clean mode cache as evidence for unchanged governed files
- AND it MUST fall back to the existing full-scope mode execution when the cache, runtime/config
  state, dirty-state, or changed-file proof is absent
- AND the pre-push full-policy stage MUST still record positive `policy_full` timing when full
  policy is triggered

#### Scenario: strict audit owner changes trigger pre-push full policy

- GIVEN a push changes strict-audit execution, cache, or quality-profile owner code
- WHEN pre-push resolves the changed-file scope
- THEN it MUST require the full-policy stage
- AND the hook timing event MUST record positive `policy_full` timing for that push

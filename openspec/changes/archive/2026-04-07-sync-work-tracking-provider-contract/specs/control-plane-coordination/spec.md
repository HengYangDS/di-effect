# Delta for control-plane-coordination

______________________________________________________________________

## ADDED Requirements

### Requirement: Work-Tracking Provider Contract Blocks Drift

The system MUST block work-tracking contract drift by validating provider policy,
environment-example requirements, and MCP contract-profile alignment together in
the standard policy and proof lanes.

#### Scenario: run_policy blocks provider-contract drift

- GIVEN the repository defines a tracked work-tracking provider contract
- WHEN the standard `run_policy` step catalog is built
- THEN it MUST include a blocking `check_work_tracking_provider_contract` step
- AND that step MUST remain distinct from the control-plane lock check so failures
  identify the broken contract surface directly

#### Scenario: provider validation enforces default and mapped MCP profiles

- GIVEN tracked work-tracking defaults and provider-to-MCP-profile mappings
- WHEN the provider contract is validated
- THEN the default provider MUST map to the default work-tracking MCP profile
- AND each tracked provider mapping MUST resolve to a contract profile whose
  `work_tracking` selection matches the expected MCP provider token
- AND unsupported or orchestration-only provider tokens MUST be rejected

#### Scenario: universal gate routes provider-contract assets to a dedicated proof

- GIVEN a changed-scope universal-gate plan includes work-tracking contract assets
- WHEN proof sets are selected for work-tracking policy, MCP assembly, env-example,
  or provider-contract checker changes
- THEN the plan MUST include a dedicated work-tracking provider-contract proof set
- AND that proof set MUST execute `check_work_tracking_provider_contract` without
  requiring a runtime provider switch

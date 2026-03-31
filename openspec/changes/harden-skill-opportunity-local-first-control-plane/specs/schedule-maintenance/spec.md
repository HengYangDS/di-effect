# Delta for schedule-maintenance

---

## ADDED Requirements

### Requirement: Schedule Surfaces Expose Skill Discovery Health

Temporal schedule maintenance MUST surface current skill-discovery artifact health in CLI
summaries, doctor output, and eligible job metadata.

#### Scenario: schedule summary includes skill-discovery status

- GIVEN `manage_temporal_schedules` builds its payload from the latest skill-discovery artifact
- WHEN it emits the terminal summary for a schedule action
- THEN the summary MUST include `skill_discovery=<status>/<inputs_status>`
- AND payload summary MUST preserve both `skill_discovery_status` and
  `skill_discovery_inputs_status`

#### Scenario: doctor escalates missing or blocking degraded inputs only

- GIVEN schedule doctor evaluates skill-discovery health
- WHEN the discovery report is missing
- THEN it MUST emit `skill_discovery_report_missing`
- AND WHEN inputs are degraded because blocking sources failed
- THEN it MUST emit `skill_discovery_inputs_degraded`
- BUT warning-only discovery inputs MUST remain non-blocking for doctor health

#### Scenario: eligible Temporal job metadata carries skill-discovery fields

- GIVEN schedule specs are materialized for `single-agent-cycle`, `opportunity-discovery`, or
  `learning-tune`
- WHEN job metadata is prepared for Temporal UI summaries and details
- THEN metadata MUST include `skill_discovery_status` and `skill_discovery_inputs_status`
- AND it MAY include degraded or warning input lists when present

#### Scenario: unrelated maintenance jobs do not inherit discovery metadata

- GIVEN schedule specs are materialized for jobs outside the opportunity-discovery surfaces
- WHEN job metadata is prepared
- THEN those jobs MUST NOT inherit skill-discovery metadata solely because the artifact exists

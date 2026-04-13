# Delta for governance

______________________________________________________________________

## ADDED Requirements

### Requirement: Tracked Skill Interface Truth Stays Vendor-Neutral

Repository workflow guidance MUST treat backend-neutral skill machine interfaces under
`skills/` as canonical truth and MUST NOT require backend-named machine docs as tracked
truth.

#### Scenario: Repo-owned skill truth stays neutral

- GIVEN a tracked skill is checked into the repository
- WHEN maintainers inspect its canonical machine document
- THEN repository truth MUST use a vendor-neutral path such as `skills/<skill>/agents/interface.yaml`
- AND backend-named files such as `openai.yaml` MUST NOT be required as canonical tracked truth

#### Scenario: Official and repo-local boundaries stay intact

- GIVEN OpenSpec and tracked skills are used together to guide change workflows
- WHEN a backend-specific host consumes repository guidance
- THEN official OpenSpec CLI semantics MUST remain primary
- AND the host MUST consume the shared neutral skill interface instead of redefining repository truth

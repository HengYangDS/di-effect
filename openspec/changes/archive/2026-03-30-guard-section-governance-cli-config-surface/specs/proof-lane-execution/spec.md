# Delta for proof-lane-execution

______________________________________________________________________

## ADDED Requirements

### Requirement: Section-Governance CLI Config Surfaces Stay Distinct

The `scripts/checks/check_section_governance.py` proof-lane entrypoint MUST keep the shared CLI
runtime-config surface distinct from the section-governance policy-config surface so direct help
rendering, direct invocation, and proof-lane composition remain warning-free and unambiguous.

#### Scenario: help renders shared and policy config flags without collision

- GIVEN an operator runs `python -m scripts.checks.check_section_governance --help`
- WHEN the command registers shared CLI adapter options and section-governance business options
- THEN it MUST expose the shared runtime-config flag on `--config`
- AND it MUST expose the section-governance policy path on a distinct flag
- AND help rendering MUST complete without duplicate-parameter warnings

#### Scenario: policy lane keeps the shared config contract intact

- GIVEN `python -m scripts.run.run_policy --mode fast --changed-only` materializes the
  `check_section_governance` step
- WHEN the proof lane composes the script through the shared CLI adapter
- THEN the step MUST preserve the shared `--config` runtime meaning
- AND script-local policy path selection MUST remain available through the dedicated policy flag
- AND the proof step MUST compose cleanly with the governed CLI framework surface

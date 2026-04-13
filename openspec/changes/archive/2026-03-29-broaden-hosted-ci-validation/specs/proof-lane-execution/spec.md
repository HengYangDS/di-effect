# Proof Lane Execution Specification Delta

______________________________________________________________________

## ADDED Requirements

### Requirement: Local CI Pipeline Mirrors Hosted CI Validation Surfaces

The local CI pipeline MUST validate hosted CI definitions through a shared hosted-CI stage
that can cover GitHub and GitLab providers without thickening the pipeline entrypoint.

#### Scenario: local CI pipeline runs one shared hosted-CI stage

- GIVEN `scripts.run.run_ci_pipeline` builds its stage plan
- WHEN hosted CI validation is enabled
- THEN it MUST include one `hosted_ci_lint` stage
- AND that stage MUST call `scripts.maintenance.hosted_ci_validation`
- AND the downstream `pre_commit`, policy, and test stages MUST keep their existing order

#### Scenario: legacy skip flag remains accepted

- GIVEN an operator still passes `--skip-gitlab-ci-lint`
- WHEN `scripts.run.run_ci_pipeline` parses its CLI options
- THEN it MUST treat that flag as a compatibility alias for `--skip-hosted-ci-lint`
- AND the hosted-CI validation stage MUST be skipped

#### Scenario: shared hosted-CI validator can target one provider or both

- GIVEN `scripts.maintenance.hosted_ci_validation` runs
- WHEN the operator selects `--target github`, `--target gitlab`, or `--target all`
- THEN the validator MUST run only the selected provider validations
- AND GitLab validation MUST continue to reuse the focused GitLab helper layer

### Requirement: Hosted CI Governance Reuses One Canonical External Tool Catalog

Hosted-CI-adjacent governance surfaces MUST reuse one canonical external quality tool catalog
for mature tool metadata, target discovery, and provider execution posture.

#### Scenario: advisory and inventory surfaces share one tool catalog

- GIVEN advisory audits and quality inventory generation inspect mature external quality tools
- WHEN they build their plans or reports
- THEN they MUST reuse one canonical catalog for tool metadata and discovered targets
- AND GitHub workflows MUST remain governed through `actionlint`
- AND GitLab hosted validation MUST prefer `glab ci lint`
- AND `gitlab-ci-local` MAY remain available only as a local fallback surface

#### Scenario: inventory artifacts report external quality tool coverage

- GIVEN `scripts.generate.generate_quality_tool_inventory` builds its payload
- WHEN mature external quality tools are discovered
- THEN the inventory MUST include external quality tool counts and target counts
- AND it MUST render the discovered external quality tools in the generated Markdown artifact

#### Scenario: direct script entrypoints remain executable

- GIVEN an operator runs `python scripts/generate/generate_quality_tool_inventory.py --help`
  or another hosted-CI-adjacent script entrypoint that imports repo-local `scripts.*` modules
- WHEN the entrypoint initializes
- THEN it MUST bootstrap the repo-local import context before importing those script modules
- AND direct script execution MUST succeed without requiring package-style invocation

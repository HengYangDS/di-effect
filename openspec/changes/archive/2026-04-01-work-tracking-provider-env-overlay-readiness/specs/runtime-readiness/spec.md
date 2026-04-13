# Delta for runtime-readiness

______________________________________________________________________

## MODIFIED Requirements

### Requirement: YouTrack Runtime Manager Owns Doctor And Recovery Convergence

The provider status CLI MUST load the tracked work-tracking env overlay by default so readiness,
control-plane lock evaluation, and runtime probes observe one merged repository-local environment
contract.

#### Scenario: provider status CLI loads tracked env overlay by default

- GIVEN an operator runs `python -m scripts.run.run_work_tracking_provider` from a repository checkout
- AND `.config/env/tools/.env.tools.local` MUST contain valid YouTrack runtime values
- WHEN the provider status CLI evaluates readiness or runtime probes
- THEN it MUST load the tracked work-tracking env overlay unless `--no-env-file` is set
- AND control-plane lock evaluation, provider summaries, and runtime probes MUST use that merged environment consistently

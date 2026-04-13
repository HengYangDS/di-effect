# Delta for kernel

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Canonical Local Environment Bootstrap Surface Is Singular

The repository kernel MUST keep local environment bootstrap singular and MUST NOT preserve retired
parallel bootstrap recipe printers as live tracked surfaces.

#### Scenario: tracked bootstrap surfaces resolve through the canonical host env

- GIVEN an operator follows tracked onboarding, runbook, or README guidance
- WHEN local environment bootstrap or repair is required
- THEN the tracked entrypoints MUST resolve through `scripts.env.manage_host_env` and the canonical
  install flow
- AND no tracked guidance MUST require `scripts.env.bootstrap_env`

#### Scenario: retired bootstrap recipe printer remains absent

- GIVEN a repo checkout after this change
- WHEN the codebase is searched for live tracked bootstrap recipe-printer surfaces
- THEN `scripts/env/bootstrap_env.py` and `tests/unit/scripts/test_bootstrap_env.py` MUST be absent
- AND the active OpenSpec change MUST describe retirement rather than preservation

# Proposal: Converge CI arm64 tooling

______________________________________________________________________

## Why

A fresh GitLab arm64 runner exposed several narrow regressions on current `dev`:

- hosted `precommit` bootstrap still depended on the wrong Taplo installation path for arm64 and
  could not rely on repo-local tool bins consistently;
- hosted Mermaid render checks pulled an x86 browser inside the arm64 runner container and failed
  before docs validation could close;
- new proof-lane entrypoints and generated inventories had drifted from the tracked runbook and
  DocOS metadata surfaces; and
- clean hosted policy runs treated missing runtime-only repo ontology and handoff recovery artifacts
  as drift even when no upstream runtime inputs existed yet.

The repository needs hosted proof lanes to stay green on a clean arm64 runner without depending on
leftover local state, x64-only bootstrap assumptions, or manually refreshed generated metadata.

______________________________________________________________________

## What Changes

In scope:

- stabilize hosted GitLab arm64 proof-lane bootstrap for repo-local tool bins and Taplo hooks
- make hosted Mermaid render use an arm64-safe browser bootstrap in root CI containers
- refresh the tracked runbook registry and DocOS metadata surfaces required by the repaired proof
  entrypoints
- treat missing default repo-ontology and handoff recovery artifacts as valid empty-state input
  when the corresponding runtime source data does not exist
- add targeted regression coverage for the empty-state policy behavior

Out of scope:

- redesigning proof-lane ownership or policy group taxonomy
- changing repo-ontology or handoff recovery behavior when source runtime inputs are present
- broader runner fleet changes outside the current hosted GitLab arm64 proof lanes

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=hosted GitLab proof lanes on clean arm64 runners MUST bootstrap
  repo-local tooling and treat missing optional runtime artifacts as empty-state rather than false
  drift; subject=ci-tooling; reuse=reuse; facet:surface=cli; facet:lifecycle=validation; facet:execution=container

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `.config/ci/gitlab-ci.yml.template`
  - `.gitlab-ci.yml`
  - `.pre-commit-config.yaml`
  - `.pre-commit-fast.yaml`
  - `docs/_generated/quality_tooling_inventory.md`
  - `docs/_meta/catalog.json`
  - `docs/guides/reference/runbook-registry.md`
  - `scripts/checks/check_handoff_recovery_contract.py`
  - `scripts/generate/generate_repo_ontology_view.py`
  - `scripts/run/run_taplo_local.py`
  - `tests/unit/scripts/test_check_handoff_recovery_contract.py`
  - `tests/unit/scripts/test_generate_repo_ontology_view.py`
  - `tests/unit/scripts/test_run_taplo_local.py`
  - `tests/unit/scripts/test_check_mermaid_render.py`

- Interfaces, migrations, or operational risks:

  - hosted GitLab arm64 proof lanes now bootstrap Taplo and repo-local tool bins without relying on
    x64-specific download assumptions
  - hosted Mermaid render now uses a system Chromium path plus root-safe Puppeteer flags instead of
    the default x86 browser download path inside arm64 CI containers
  - generated CLI and DocOS inventory artifacts must stay in sync with the repaired proof-lane
    entrypoints
  - repo ontology and handoff recovery policy checks now distinguish a true empty runtime state from
    stale generated artifact drift

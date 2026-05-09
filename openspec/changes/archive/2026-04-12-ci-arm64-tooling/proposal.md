# Proposal: Converge CI arm64 tooling

---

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

---

## What Changes

In scope:

- stabilize hosted GitLab arm64 proof-lane bootstrap for repo-local tool bins and Taplo hooks
- make hosted Mermaid render use an arm64-safe browser bootstrap in root CI containers
- refresh the tracked runbook registry and DocOS metadata surfaces required by the repaired proof
  entrypoints
- treat missing default repo-ontology and handoff recovery artifacts as valid empty-state input when
  the corresponding runtime source data does not exist
- add targeted regression coverage for the empty-state policy behavior

Out of scope:

- redesigning proof-lane ownership or policy group taxonomy
- changing repo-ontology or handoff recovery behavior when source runtime inputs are present
- broader runner fleet changes outside the current hosted GitLab arm64 proof lanes

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=hosted GitLab proof lanes on clean arm64 runners MUST bootstrap
  repo-local tooling and treat missing optional runtime artifacts as empty-state rather than false
  drift; subject=ci-tooling; reuse=reuse; facet:surface=cli; facet:lifecycle=validation;
  facet:execution=container

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - `.config/ci/gitlab-ci.yml.template`
  - `.gitlab-ci.yml`
  - `.pre-commit-config.yaml`
  - `.pre-commit-fast.yaml`
  - `docs/_generated/quality_tooling_inventory.md`
  - `docs/_meta/catalog.json`
  - `docs/guides/reference/runbook-registry.md`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/checks/runtime/handoff_recovery.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/repo_ontology/cli/generate.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/format/cli/taplo_local.py`
  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/control_plane/checks/runtime/test_handoff_recovery.py
    ```

  - `tests/unit/di_effect_tooling/repo_ontology/cli/test_generate.py`
  - `tests/unit/di_effect_tooling/format/cli/test_taplo_local.py`
  - `tests/unit/di_effect_tooling/docs/quality/mermaid_render_check/`

- Interfaces, migrations, or operational risks:

  - hosted GitLab arm64 proof lanes now bootstrap Taplo and repo-local tool bins without relying on
    x64-specific download assumptions
  - hosted Mermaid render now uses a system Chromium path plus root-safe Puppeteer flags instead of
    the default x86 browser download path inside arm64 CI containers
  - generated CLI and DocOS inventory artifacts must stay in sync with the repaired proof-lane
    entrypoints
  - repo ontology and handoff recovery policy checks now distinguish a true empty runtime state from
    stale generated artifact drift

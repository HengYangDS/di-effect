# Proposal: Config Layout Frontloaded Gate Coverage

---

## Why

The CI Mermaid browser installer failure exposed a gate-placement gap. The repository already had a
config-layout checker, and full hosted tests eventually reported that
`.config/ci/scripts/install_mermaid_browser.sh` was not registered in
`.config/tooling/repo/config_layout.toml`. The default commit and changed-scope policy paths did not
frontload that checker for `.config/ci/scripts` changes, so the first blocking signal came from a
remote full unit-test lane.

## What Changes

In scope:

- Run `di-effect repo check config layout` from both pre-commit configs when `.config/**` changes.
- Add `Check config layout` to the policy catalog with `requires=['config']`, so fast changed-scope
  policy runs it for `.config/ci/**` changes.
- Add tests proving `.config/ci/scripts` changes select the policy step and both pre-commit lanes
  contain the frontloaded hook.

Out of scope:

- Changing the config-layout rules themselves.
- Adding a second `.config` authority.
- Replacing full CI or full unit tests; they remain the full proof layer.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=config-layout-frontloaded-gate-coverage; reuse=extend;
  change=Config-layout proof runs in default pre-commit and changed-scope policy for `.config/**`
  changes before hosted CI becomes the first layout diagnostic; facet:lifecycle=validation

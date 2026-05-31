# Proposal: CI Mermaid Browser Script Layout Contract

---

## Why

The hosted GitLab Mermaid browser bootstrap was moved into
`.config/ci/scripts/install_mermaid_browser.sh`, but the config-layout contract still treated that
file as unregistered residue. Full hosted CI caught the mismatch in the Python 3.12 portability
lane:

- job: `18198 python-portability: [3.12]`
- failing test:

  ```text
  tests/unit/di_effect_tooling/repo/config/test_layout_policy.py::test_config_layout_check_enforces_ci_role_directories
  ```

- diagnostic: `.config/ci/scripts/install_mermaid_browser.sh is not an allowed file`

This should be caught by the config-layout contract before remote hosted CI, so the script must be
registered in the same policy surface that governs the rest of `.config/ci/scripts`.

## What Changes

In scope:

- Add the Mermaid browser installer to `.config/ci` required files and script allowlist policy.
- Update the config-layout unit test that snapshots allowed CI script files.
- Add an OpenSpec scenario tying hosted Mermaid browser bootstrap scripts to config-layout
  registration.

Out of scope:

- Changing hosted GitLab job behavior.
- Changing the Mermaid browser installer implementation.
- Adding a second CI layout authority outside `.config/tooling/repo/config_layout.toml`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=hosted-gitlab-mermaid-browser-bootstrap-layout-contract;
  reuse=extend; change=Tracked hosted Mermaid browser bootstrap scripts are registered in
  config-layout policy required-file inventory before hosted CI executes them;
  facet:lifecycle=validation

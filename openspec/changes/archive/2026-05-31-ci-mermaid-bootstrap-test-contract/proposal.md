# Proposal: CI Mermaid Bootstrap Test Contract

---

## Why

The hosted GitLab Mermaid browser bootstrap moved from inline YAML into
`.config/ci/scripts/install_mermaid_browser.sh` in commit `b3f675507`. The full CI test suite caught
one remaining projection test that still expected the old inline `set -euo pipefail` marker inside
the docs job script.

## What Changes

In scope:

- Update the Python runtime policy test so non-portability docs jobs assert the runtime check runs
  before the Mermaid browser installer script.
- Keep the test focused on execution order rather than the installer's private shell body.

Out of scope:

- Changing hosted GitLab runtime behavior.
- Changing Python runtime lane definitions.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=hosted-gitlab-mermaid-browser-bootstrap-test-contract;
  reuse=extend; change=Hosted GitLab projection tests assert the Mermaid browser installer script
  boundary and runtime ordering rather than an inline shell implementation detail;
  facet:lifecycle=validation

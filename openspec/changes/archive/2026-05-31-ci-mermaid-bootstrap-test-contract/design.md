# Design: CI Mermaid Bootstrap Test Contract

---

## Context

The previous test used an inline shell token as a proxy for Mermaid browser bootstrap ordering. That
was acceptable while the bootstrap lived inside the GitLab YAML anchor, but it became stale when the
bootstrap was moved into a tracked script. The canonical boundary is now the script call, not the
script body.

## Approach

Change the test to assert:

- Node installation still precedes the docs job runtime check.
- The docs job runtime check still precedes Mermaid browser bootstrap.
- Mermaid browser bootstrap is represented by `sh .config/ci/scripts/install_mermaid_browser.sh`.

This keeps the test aligned with the projection contract without inspecting implementation details
inside the installer script.

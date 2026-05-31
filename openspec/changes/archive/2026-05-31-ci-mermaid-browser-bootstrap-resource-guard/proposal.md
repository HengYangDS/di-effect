# Change: CI Mermaid Browser Bootstrap Resource Guard

## Summary

Hosted GitLab Mermaid rendering proof installs the full Debian `chromium` package when the browser
bootstrap runs fail-closed. On the Linux/arm64 runner this can be killed during package installation
before any repository policy gate executes. Move the browser bootstrap into a tracked script that
preserves changed-only skip decisions, recovers shallow diff bases when possible, and prefers a
smaller headless Chromium shell package before full Chromium fallback.

## Problem

The `dev` pipeline for commit `9766e03b2` failed in the `policy` job before policy execution:

- job: `18155 policy`
- failure:
  `/usr/bin/bash: line 363: 1009 Killed apt-get install -y --no-install-recommends chromium`
- scope: hosted GitLab Linux/arm64 browser bootstrap

This failure was not catchable by commit hooks or local pre-push gates because the local host
already had enough runtime surface to complete the proof. The missing mechanism was a hosted-runner
resource contract for Mermaid browser bootstrap.

## Intent

- Keep Mermaid render proof fail-closed when full/scheduled proof or Mermaid-sensitive changes
  require it.
- Avoid installing a heavyweight desktop Chromium package when a headless browser package is
  available.
- Restore a missing shallow diff base before falling back to browser installation.
- Keep `.gitlab-ci.yml` a generated projection of the hosted GitLab template.

## Non-Goals

- Do not weaken Mermaid rendering requirements when Mermaid proof is selected.
- Do not skip hosted CI proof for CI template changes.
- Do not introduce a separate CI authority layer outside `.config/ci`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=hosted-gitlab-mermaid-browser-bootstrap; reuse=extend;
  change=Hosted GitLab Mermaid browser proof preserves changed-only selection, attempts shallow
  diff-base recovery, and prefers a resource-bounded headless Chromium package before full Chromium
  fallback; facet:lifecycle=validation

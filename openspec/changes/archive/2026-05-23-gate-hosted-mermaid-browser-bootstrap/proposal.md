# Proposal: Gate Hosted Mermaid Browser Bootstrap

---

## Why

On 2026-05-23, hosted GitLab fast proof lanes install the Chromium browser stack before policy or
docs proof can decide whether Mermaid rendering is relevant. On clean arm64 runners that pulls a
large browser dependency set even for diffs whose changed Markdown contains no Mermaid fences.

The CI bootstrap should stay fail-closed when the proof scope is broad or Mermaid-relevant, while
avoiding browser installation for fast changed-scope runs that can prove Mermaid render is outside
scope.

## What Changes

In scope:

- Make the hosted GitLab Mermaid browser bootstrap diff-aware.
- Install the browser for full, scheduled, unavailable-diff, CI/Mermaid runtime changes, Mermaid
  config changes, or changed Markdown containing Mermaid fences.
- Skip browser bootstrap for fast changed-scope diffs without Mermaid-relevant inputs.
- Update hosted CI docs, spec, generated GitLab projection, and focused template tests.

Out of scope:

- Changing Mermaid render semantics.
- Replacing the hosted runner image.
- Removing Node bootstrap.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=hosted-mermaid-browser-bootstrap; reuse=refine; change=hosted
  GitLab proof lanes avoid Chromium bootstrap when a fast changed-scope diff proves Mermaid render
  is not selected; facet:lifecycle=validation

## Impact

- Affected paths:

  - `.config/ci/gitlab-ci.yml.template`
  - `.gitlab-ci.yml`
  - `.config/ci/README.md`
  - `openspec/specs/proof-lane-execution/spec.md`
  - `tests/unit/di_effect_tooling/repo/ci/test_gitlab_bootstrap_paths.py`

- Operational risks:

  - Fast changed-scope Mermaid relevance detection must fail closed when diff context is missing.
  - Full and scheduled lanes preserve existing browser bootstrap behavior.

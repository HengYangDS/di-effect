# Design: Bootstrap git in GitLab proof lanes

## Context

The hosted GitLab template now runs several git-aware proof steps on slim Linux images:

1. policy and docs jobs resolve commit ranges with `git cat-file` / `git diff`; and
1. gitleaks and other changed-scope jobs depend on the repository being git-readable.

`python:3.12-slim` does not guarantee `git` is present, so the proof lane currently relies on an
ambient tool assumption instead of declaring the dependency explicitly.

______________________________________________________________________

## Decisions

1. Bootstrap `git` in the shared GitLab `before_script`.
   The dependency belongs at the shared job bootstrap layer because multiple proof lanes require it
   before job-specific scripts run.
1. Keep the bootstrap package-manager-aware but minimal.
   `apt-get`, `apk`, and `microdnf` cover the common Linux container bases used by this repo's
   hosted template family without introducing platform-specific project scripts.
1. Lock the template contract with one targeted regression.
   A direct template assertion is enough here because the change is a YAML/runtime contract, not a
   Python behavior change.

______________________________________________________________________

## Consequences

- Hosted GitLab proof lanes no longer fail early just because a slim image omitted `git`.
- The fix stays narrow and independent from the larger shared branch work.
- Future template refactors must preserve explicit git bootstrap or update the proof-lane contract.

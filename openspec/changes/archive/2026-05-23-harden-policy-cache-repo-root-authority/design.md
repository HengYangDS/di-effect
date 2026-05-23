# Design

## Decision

The cache path root authority is:

1. `DI_EFFECT_REPO_ROOT`, when set.
1. The caller-provided root, otherwise.

Absolute cache path values still resolve to themselves. Empty values still mean “no explicit
override.” Relative explicit values and relative default paths use the cache base root.

## Boundary

This change does not alter cache payload schema, fingerprint keys, or cache hit comparison. It only
chooses the base directory for relative cache path text, relative default paths, and diagnostic path
display.

## Rejected Alternative

Adding more CI-only path normalization in `.gitlab-ci.yml` would preserve split authority between
runtime code and hosted wrappers. The runtime resolver is the right SSOT because local policy,
GitLab, and GitHub all consume the same cache path API.

# Proposal: Exclude GitLab local markdownlint runtime

---

## Why

Docs checks must report repository documentation issues, not generated local CI runtime residue.
After GitLab local emulation creates `.gitlab-ci-local/**`, markdownlint currently scans Docker
build copies, cache archives, and vendored package README files under that ignored runtime root.
That turns a clean repository docs check into hundreds of unrelated markdownlint failures.

## What Changes

In scope:

- Exclude `.gitlab-ci-local/**` from the default markdownlint config.
- Exclude `.gitlab-ci-local/**` from the strict markdownlint config.
- Add a focused config test so the exclusion cannot drift silently.

Out of scope:

- Waiving markdownlint rules for tracked repository documentation.
- Deleting local GitLab emulation artifacts as part of docs checks.
- Changing GitLab local emulation output locations.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=gitlab-local-markdownlint-scope; reuse=extend;
  change=markdownlint proof lanes exclude generated GitLab local runtime artifacts while retaining
  repository-authored Markdown coverage; facet:lifecycle=validation; facet:surface=docs,cli;
  facet:authority=repo-local

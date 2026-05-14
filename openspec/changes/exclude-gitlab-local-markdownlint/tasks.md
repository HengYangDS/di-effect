# Tasks: Exclude GitLab local markdownlint runtime

---

## Status

- State: in-progress
- Progress: 3/4 completed
- Last Updated: 2026-05-14

---

## Implementation

- [x] 1. Add `.gitlab-ci-local/**` to default markdownlint ignores.
- [x] 2. Add `.gitlab-ci-local/**` to strict markdownlint ignores.

---

## Validation

- [x] 3. Add a focused config regression test.

---

## Closeout

- [ ] 4. Validate docs check in a checkout containing `.gitlab-ci-local/**` residue after
  integration.

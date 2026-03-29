# Release Hub

- **Status**: Active
- **Last Updated**: 2026-03-24

This directory hosts release artifacts and publishing guides for di-effect.

## Contents

- [CHANGELOG.md](CHANGELOG.md): cumulative changes (Unreleased -> tagged releases).
- [release-notes-v030.md](release-notes-v030.md): versioned release notes (latest example).
- [gitlab-release-guide.md](gitlab-release-guide.md): step-by-step release creation.

---

## Release Flow (Quick)

1. Update [CHANGELOG.md](CHANGELOG.md) and create a new release notes file.
1. Run policy + tests
   ([RUN-01](../../guides/reference/runbook-registry.md#policy--quality-gates),
   [RUN-10](../../guides/reference/runbook-registry.md#tests)) and verify artifacts.

1. Tag the release and follow [gitlab-release-guide.md](gitlab-release-guide.md).

---

## References

- [Onboarding Contribution Guide](../../onboarding/contributing.md)
- [Docs Portal](../../portal/README.md)

# Design: Simplify Hosted Gitleaks Binary Lane

---

## Context

Hosted `gitleaks` now uses a thin bootstrap for ordinary push pipelines, but the scheduled path
still routes through pre-commit. That creates a split mechanism:

- ordinary proof uses the downloaded gitleaks binary;
- scheduled proof uses a pre-commit hook that is declared upstream as `language: golang`;
- the hosted job installs only `pre-commit`, not Go.

The split adds runtime cost and a latent schedule-only failure mode while both paths ultimately need
the same `.gitleaks.toml` policy and JSON artifact.

---

## Decisions

- Use the downloaded gitleaks binary for both hosted secret-scan modes.
- Treat schedule as a scan-scope selector, not a different toolchain selector.
- Run scheduled hosted scans without `--log-opts` so gitleaks scans repository history from the
  configured source.
- Keep ordinary scans on provider-resolved `base..head`, falling back to the current commit when no
  base commit is available.
- Use `alpine:3.20` only on the GitLab `gitleaks` job because that lane no longer needs Python.
- Keep the local `di-effect repo check quality gitleaks` pre-commit mode unchanged.

---

## Risks / Trade-offs

- Risk: Alpine lacks tools that Debian slim happened to provide. Mitigation: the shared GitLab
  checkout anchor installs missing `git` and job-local `curl`, and Alpine already provides CA
  certificates and tar.
- Risk: A schedule scan no longer exercises the pre-commit wrapper in hosted CI. Mitigation: focused
  local tests keep the pre-commit hook contract tied to `.pre-commit-config.yaml`, while hosted CI
  directly proves the shared gitleaks policy through `.gitleaks.toml`.

---

## Migration Plan

- Update hosted CI templates.
- Regenerate hosted CI projections.
- Update focused CI and local gitleaks tests.
- Update proof specs and CI template consistency tokens.
- Validate template sync, focused tests, GitLab local gitleaks, OpenSpec checks, and fast policy.

---

## Open Questions

None.

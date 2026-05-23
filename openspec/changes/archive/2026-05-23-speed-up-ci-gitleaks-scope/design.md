# Design: Speed Up CI Gitleaks Scope

---

## Context

Before this change, the hosted `gitleaks` job installed the same gitleaks binary used for JSON
reporting and executed two proofs in one push/MR pipeline:

- a full-repository pre-commit hook run with `--all-files`;
- a direct gitleaks binary scan over `base..head`, or the current commit when no base is available.

The second proof is the commit-boundary gate for newly introduced secrets. The first proof is broad
historical coverage and does not need to run on every ordinary source push when scheduled CI can own
that cadence.

Local GitLab emulation also exposed that policy-registry false positives were suppressed through
commit and line fingerprints in `.gitleaksignore`. Those fingerprints are brittle for generated
registry files and synthetic baseline commits, so stable schema-key false positives need a shared
gitleaks configuration rule.

---

## Goals / Non-Goals

**Goals:**

- Preserve blocking commit-range secret detection for ordinary hosted CI.
- Move full-repository secret scanning to scheduled CI.
- Keep stable false positives in one gitleaks configuration surface.
- Keep GitHub and GitLab CI projections generated from their tracked templates.

**Non-Goals:**

- Change gitleaks versions.
- Add a new secret-scanning tool.
- Change unrelated CI job selection.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `proof-baseline` owns minimum proof thresholds and CI proof behavior.

- Repo-local extensions retained:

  - CI templates under `.config/ci/` remain the source for hosted CI projections.
  - `.gitleaks.toml` is the fixed-path gitleaks configuration consumed by pre-commit, hosted CI, and
    the repo-local wrapper.
  - Template-sync validation remains the projection gate.

- Rejected parallel workflow:

  - A separate secret-scan capability would duplicate `proof-baseline`; this is a proof-lane scope
    refinement, not a new semantic owner.

---

## Decisions

- Gate the full-repository pre-commit gitleaks run on scheduled CI only. This keeps broad repository
  history scanning without forcing every ordinary pipeline to repeat it.
- Keep the existing direct gitleaks binary commit-range scan in every hosted `gitleaks` job. This is
  the blocking check for newly introduced secrets.
- Replace policy-registry fingerprint suppressions with a path plus line-pattern allowlist in
  `.gitleaks.toml`. Fingerprints remain available in `.gitleaksignore` only for exceptional one-off
  suppressions.
- Add template tests rather than relying on prose so future CI edits cannot accidentally restore the
  expensive always-on full scan.

---

## Risks / Trade-offs

- Risk: an old pre-existing secret may be found by a scheduled full scan instead of on the next
  ordinary push. Mitigation: ordinary pushes still block newly introduced secrets through the
  commit-range scan; scheduled CI retains full historical coverage.

---

## Migration Plan

- Update hosted CI source templates.
- Add shared gitleaks config and point pre-commit, hosted CI, and the local wrapper at it.
- Regenerate GitHub and GitLab hosted CI projections.
- Add unit tests for the scheduled full-scan contract.
- Validate template sync, targeted CI tests, OpenSpec, and fast policy.

---

## Open Questions

None.

# Design: Thin Gitleaks CI Bootstrap

---

## Context

The 2026-05-24 hosted GitLab `dev` and `master` pipelines proved that the first gitleaks scope
change worked: ordinary push pipelines skipped the scheduled full-repository pre-commit scan and ran
a direct commit-range binary scan. The binary scan reported 2 commits scanned, 128 ms scan time, and
no leaks.

The same pipeline traces showed that the job-level wall time remained high because the GitLab
`gitleaks` job inherited the global CI bootstrap:

- install missing `git` and CA certificates;
- upgrade `pip` and install `uv`;
- install the full development dependency lock;
- run the repo dev-toolchain runtime check;
- install pre-commit;
- install `curl`;
- archive dependency and policy cache paths.

For ordinary push and merge-request secret scans, only `git`, `curl`, the gitleaks binary, and the
checkout repair path are required.

---

## Goals / Non-Goals

**Goals:**

- Make ordinary hosted `gitleaks` independent from full Python development dependency bootstrap.
- Keep scheduled pre-commit full-scan behavior available.
- Keep GitLab linked-worktree repair behavior shared instead of copied.
- Keep hosted and local gitleaks pre-commit contract checks aligned with the thinner hosted command.
- Select the gitleaks binary artifact by runner architecture.
- Keep GitHub and GitLab CI projections generated from their tracked templates.

**Non-Goals:**

- Change gitleaks versions.
- Add a custom CI image.
- Change unrelated job selection, cache policy, or proof semantics.

---

## Decisions

- Extract the GitLab git/CA install and linked-worktree repair block into one YAML anchor so global
  bootstrap and the thin `gitleaks` job share the same checkout contract.
- Route `curl` into that anchor through a job-local extra-package variable so GitLab `gitleaks` uses
  one package-manager pass for required system tools.
- Give GitLab `gitleaks` an empty `before_script`, `after_script`, and `cache` so it does not run
  repo-wide dependency bootstrap or cache writeback.
- Keep schedule-triggered full scans as pre-commit runs, but install only `pre-commit` in that
  branch instead of the full repo dev lock.
- Treat native `pre-commit run gitleaks --config .pre-commit-config.yaml` and the local
  `di-effect repo pre-commit run --hook gitleaks` wrapper as the same config/stage contract for
  focused drift tests.
- Keep ordinary push and merge-request scans on the direct gitleaks binary path.
- Detect `x64` versus `arm64` runner architecture before downloading the gitleaks release artifact.

---

## Risks / Trade-offs

- Risk: GitLab local emulation may expose linked-worktree metadata drift because the `gitleaks` job
  bypasses the global before-script. Mitigation: the same git checkout repair anchor runs inside the
  `gitleaks` script before any git command.
- Risk: scheduled pre-commit full scans now use the upstream `pre-commit` CLI directly rather than
  the repo wrapper. Mitigation: the hook id, config path, all-files scope, and manual hook stage are
  preserved, while the ordinary commit-range binary scan remains the blocking proof.

---

## Migration Plan

- Update hosted GitLab and GitHub source templates.
- Regenerate hosted CI projections.
- Align CI template consistency and hosted/local gitleaks pre-commit contract tests.
- Add tests for thin gitleaks bootstrap and architecture-specific binary selection.
- Validate template sync, targeted CI tests, GitLab local `gitleaks`, OpenSpec, and fast policy.

---

## Open Questions

None.

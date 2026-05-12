# Design: Fix Hosted Gitleaks Stage Contract

---

## Context

`di-effect repo pre-commit run` intentionally defaults to `.pre-commit-fast.yaml` for fast local
proof lanes. Hosted gitleaks jobs invoked that command without `--pre-commit-config`, while asking
for `--hook gitleaks --hook-stage manual`. Because gitleaks lives in the full config, hosted CI
reported that no gitleaks hook existed in the manual stage.

---

## Goals / Non-Goals

**Goals:**

- Keep the fast pre-commit default intact for ordinary local proof lanes.
- Make hosted gitleaks jobs explicitly select the full pre-commit config.
- Ensure the local gitleaks command surface builds the same pre-commit command.
- Add a local proof mode that validates only the pre-commit contract when the binary scan is covered
  separately.
- Front-load the failure through focused tests and closeout guidance.

**Non-Goals:**

- Replacing the hosted binary range scan.
- Changing historical leak ignore policy.
- Moving gitleaks into `.pre-commit-fast.yaml`.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official new change`
  - `di-effect repo openspec official validate --changes`

- Repo-local extensions retained:

  - `di-effect repo openspec check change-completeness`
  - `di-effect ci templates sync --target github,gitlab --check --require-present`
  - `di-effect docs artifacts control --check`

- Rejected parallel workflow:

  - A separate hosted-only gitleaks wrapper was rejected because the same invariant belongs to the
    existing proof-lane execution contract and the command-plane gitleaks surface.

---

## Decisions

- Use `.pre-commit-config.yaml` explicitly in hosted gitleaks commands because the fast config is a
  local optimization and does not own heavy security hooks.
- Keep `stages: [manual]` on the full-config gitleaks hook because hosted gitleaks invokes the hook
  as an explicit manual policy lane.
- Add `--skip-binary` to `di-effect repo check quality gitleaks` so local validation can prove
  pre-commit stage/config wiring separately from binary baseline adjudication.
- Test the contract across templates, generated hosted files, local CLI construction, and pre-commit
  hook metadata so future drift fails before remote CI.

---

## Risks / Trade-offs

- Risk: local operators may treat `--skip-binary` as a full secrets scan. Mitigation: document it as
  a pre-commit stage-contract proof mode only.
- Risk: hosted templates and generated projections can drift. Mitigation: keep
  `di-effect ci templates sync --target github,gitlab --check --require-present` in closeout
  guidance and tests.

---

## Migration Plan

- Update full pre-commit hook metadata.
- Update hosted templates and generated projections.
- Update local gitleaks command construction and tests.
- Refresh generated inventory and DocOS artifacts.
- Prove through focused tests, command-plane gitleaks pre-commit validation, GitLab local, and
  GitHub act.

---

## Open Questions

- None.

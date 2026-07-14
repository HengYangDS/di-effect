# Tasks: Fix Hosted Gitleaks Stage Contract

---

## Status

- State: archived
- Progress: 10/10 completed
- Last Updated: 2026-05-12

---

## Change Preparation

- [x] 0.1 Confirm remote CI failure class and affected proof lane.
- [x] 0.2 Confirm capability routing to `proof-lane-execution`.
- [x] 0.3 Record proposal, design, and delta spec artifacts.

---

## Implementation

- [x] 1.1 Make the full-config gitleaks hook a manual-stage hook.
- [x] 1.2 Make GitLab and GitHub hosted gitleaks commands select `.pre-commit-config.yaml`.
- [x] 1.3 Align the local gitleaks command-plane surface with the hosted pre-commit command.
- [x] 1.4 Add local tests binding hosted templates, generated projections, command construction, and
  hook stage metadata.
- [x] 1.5 Update closeout guidance, skill guidance, generated inventory, and DocOS artifacts.

---

## Validation

- [x] 2.1 Run focused format, lint, unit, template, DocOS, skill activation, and runtime-floor
  checks.
- [x] 2.2 Run GitLab local and GitHub act before local closeout.

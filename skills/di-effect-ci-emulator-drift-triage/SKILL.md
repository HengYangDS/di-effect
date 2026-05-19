---
name: di-effect-ci-emulator-drift-triage
description: Triage and harden hosted CI bootstrap drift in di-effect. Use when GitHub act, GitLab local, hosted CI, command-plane bootstrap, changed-scope transport, sitecustomize startup, DI_EFFECT_PYTHON, or MCP smoke evidence diverges between local and hosted runners.
---

# di-effect CI Emulator Drift Triage

---

## Overview

Use this skill when a CI failure appears only in hosted runners or local emulators, or when the
failure depends on startup interpreter state, copied workspaces, MCP runtime evidence, or
changed-scope discovery. The goal is to fix the shared bootstrap mechanism and prove both local
emulators before remote publication.

---

## Workflow

1. Establish the execution boundary.
1. Confirm primary checkout state, current task worktree, branch role, and whether push is allowed.
1. Read the closeout order in [`.config/ci/README.md`](../../.config/ci/README.md).
1. Apply the pre-flight, in-flight, and post-closeout hardening loop in
   [references/hosted_ci_drift_reference.md](references/hosted_ci_drift_reference.md).
1. When Markdown, OpenSpec, or skill files changed, run the Markdown format and line-break checks
   before emulator copies make the file context harder to inspect.
1. Reproduce through emulators before narrowing to focused tests.
1. Run GitLab local fast when GitLab or general hosted bootstrap drift is suspected.
1. Run the GitLab local portability matrix when interpreter compatibility, dev requirements, old
   pip, or Python 3.12+ behavior is in scope.
1. Run GitHub `act` fast when GitHub Actions, setup-python, cache, copied checkout, or thin git
   history behavior is in scope.
1. Classify the first failing lane.
1. Capture command, exit code, first failing step, interpreter evidence such as `python=...`, and
   the smallest rerun scope.
1. For GitLab local, inspect `.gitlab-ci-local/output/<job>.log`.
1. For GitHub `act`, use the failing step output and preserve the full emulator command.
1. Classify warnings before accepting a green emulator. Missing cache/artifact paths, pip/uv
   bootstrap warnings, copied-worktree git repair, unavailable external tools, and fallback scope
   messages can indicate local/hosted drift.
1. Fix the shared mechanism.
1. Prefer governance-facts transport, command-plane bootstrap, MCP venv re-exec, generated-artifact
   sync, or epoch-compatible test hardening over last-mile test patches.
1. Prove the hardened path.
1. Run the Markdown format and line-break checks, emulator pair, DocOS registry check, Python 3.12
   epoch readiness check, and changed tests before task closeout.

---

## Decision Rules

- Do not use system `python3` as validation evidence; use `di-effect` command-plane surfaces.
- Do not treat one emulator as proof for the other; GitHub `act` and GitLab local have distinct
  checkout and bootstrap behavior.
- Do not rerun broad gates repeatedly while the first failure is unclassified.
- Do not push `task/*` or `integration/*`; when remote verification is allowed, export a `submit/*`
  branch through the repo task-branch workflow.
- If MCP smoke reports a missing dependency, first verify the client interpreter and repo-local MCP
  venv selection before adding dependencies.
- If a warning comes from repo-owned bootstrap, fix or classify it before closeout. Known external
  action/runtime warnings may be recorded only after repo-owned warnings are absent.
- If a failure appears only on a retired interpreter or an older container image, inspect
  language/runtime feature assumptions and tool option drift before patching a single test.
- If an active OpenSpec change reaches all tasks complete, archive through official OpenSpec
  semantics instead of leaving an active completed change.

---

## References

- Closeout command order and failure discipline:
  [references/hosted_ci_drift_reference.md](references/hosted_ci_drift_reference.md)

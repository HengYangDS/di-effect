---
name: di-effect-ci-runtime-parity-diagnosis
description: Diagnose and harden CI runtime parity across local gates, emulators, remote GitHub Actions, and remote GitLab pipelines in di-effect. Use when hosted CI, GitHub Actions workflow runs, GitLab pipelines/jobs, remote pipeline scheduler stalls or manual retries, GitHub act, GitLab local, command-plane bootstrap, changed-scope transport, sitecustomize startup, DI_EFFECT_PYTHON, artifact/cache upload, or MCP smoke evidence diverges by runner.
---

# DI Effect CI Runtime Parity Diagnosis

---

## Overview

Use this skill when a CI failure or scheduler residual appears only in remote GitHub/GitLab CI,
hosted runners, or local emulators, or when the failure depends on runner image, startup interpreter
state, copied workspaces, artifacts, caches, MCP runtime evidence, or changed-scope discovery. The
goal is to fix the shared mechanism and prove the relevant local emulator before remote publication
or rerun.

---

## Workflow

1. Establish the execution boundary.
1. Confirm primary checkout state, current task worktree, branch role, and whether push is allowed.
1. Classify the observed signal source: remote GitHub Actions workflow/job, remote GitLab
   pipeline/job, GitHub `act`, GitLab local, or local `di-effect` gate.
1. For remote-only failures or scheduler residuals, capture provider, run or pipeline URL/id, commit
   SHA/ref, job name when present, runner image when present, first failing or stuck state excerpt,
   artifact/cache warning, manual retry posture, and whether the branch is an allowed `submit/*`,
   `dev`, or `master` publication surface.
1. For GitLab hosted pipelines, record the latest provider status through
   `di-effect ci evidence gitlab-pipelines` so stale retained residuals close through structured
   evidence rather than chat memory.
1. Read the closeout order in [`.config/ci/README.md`](../../.config/ci/README.md).
1. Apply the pre-flight, in-flight, and post-closeout hardening loop in
   [references/ci_runtime_parity_reference.md][skill-ci-runtime-parity-reference].
1. When Markdown, OpenSpec, or skill files changed, run the Markdown format and line-break checks
   before emulator copies make the file context harder to inspect.
1. Reproduce remote failures through the matching hosted template or emulator before narrowing to
   focused tests.
1. Run GitLab local fast when GitLab or general hosted bootstrap drift is suspected.
1. Run the GitLab local portability matrix when interpreter compatibility, dev requirements, old
   pip, or Python 3.12+ behavior is in scope.
1. Run GitHub `act` fast when GitHub Actions, setup-python, cache, copied checkout, or thin git
   history behavior is in scope.
1. Classify the first failing remote, hosted, or emulator lane.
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
  checkout and bootstrap behavior. Remote GitHub Actions and GitLab hosted pipelines are separate
  provider evidence, not aliases for local emulators.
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
- If a remote provider failure is the same local gate failure reproduced without runner drift, route
  the gate choice and failure bucket back to `$di-effect-quality-gate-triage`.

---

## References

- Closeout command order and failure discipline:
  [references/ci_runtime_parity_reference.md](references/ci_runtime_parity_reference.md)

[skill-ci-runtime-parity-reference]: references/ci_runtime_parity_reference.md

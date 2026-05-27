# Release Notes - di-effect v0.4.0

- **Status**: Active
- **Last Updated**: 2026-05-14
- **Release Date**: 2026-05-14
- **Git Tag**: v0.4.0
- **Merge Commit**: Recorded by the v0.4.0 tag target

## Overview

di-effect v0.4.0 is a governance and release-train convergence release. It advances all tracked
packages from `0.3.1` to `0.4.0`, aligns internal dependency floors, and lands the operational work
that made decision records, OpenSpec lifecycle, task worktree closeout, MCP bootstrap scope, and
hosted CI proof paths stricter and more repeatable.

## Package impact summary

Package READMEs link back to the central release hub, so this table is the fast path when you need
package-scoped context without scattering release history back into package roots. Row order is
seeded from [CHANGELOG.md](../../../CHANGELOG.md).

| Package                                                                          | Impact                                                                                    | Scan first                                                                |
| -------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- | ------------------------------------------------------------------------- |
| [`di-effect-tooling`](../../../packages/di-effect-tooling/README.md)             | Major governance, release, CI, worktree, MCP, and decision automation convergence.        | Policy gates, release helpers, task-worktree and decision-record tooling. |
| [`di-effect-cli`](../../../packages/di-effect-cli/README.md)                     | Operator-facing control-plane and task-worktree commands inherit the stricter workflows.  | Control-plane, compact, worktree, and release command surfaces.           |
| [`di-effect-core`](../../../packages/di-effect-core/README.md)                   | Release-train metadata advances without a new runtime API break.                          | Dependency floors and package metadata.                                   |
| [`di-effect-data`](../../../packages/di-effect-data/README.md)                   | Release-train metadata advances with no new pipeline runtime migration.                   | Dependency floors and data-platform docs.                                 |
| [`di-effect-orchestration`](../../../packages/di-effect-orchestration/README.md) | Release-train metadata advances with no new orchestration adapter migration.              | Dependency floors and governance capability notes.                        |
| [`di-effect-surface`](../../../packages/di-effect-surface/README.md)             | Release-train metadata advances with the shared governance baseline.                      | Dependency floors and README release-history links.                       |
| [`di-effect-adapters`](../../../packages/di-effect-adapters/README.md)           | Release-train metadata advances with the shared governance baseline.                      | Dependency floors and adapter package metadata.                           |
| [`di-effect-ai`](../../../packages/di-effect-ai/README.md)                       | Release-train metadata advances with the shared governance baseline.                      | Dependency floors and AI package metadata.                                |
| [`di-effect-governance`](../../../packages/di-effect-governance/README.md)       | Release-train metadata advances with strengthened governance documentation.               | Dependency floors and governance package metadata.                        |
| [`di-effect-observability`](../../../packages/di-effect-observability/README.md) | Release-train metadata advances with the shared governance baseline.                      | Dependency floors and observability package metadata.                     |
| [`di-effect-security`](../../../packages/di-effect-security/README.md)           | Release-train metadata advances with the shared governance baseline.                      | Dependency floors and security package metadata.                          |
| [`di-effect-test`](../../../packages/di-effect-test/README.md)                   | Release-train metadata advances alongside stricter test fixture behavior.                 | Dependency floors and decision fixture tests.                             |
| [`di-effect-stdlib`](../../../packages/di-effect-stdlib/README.md)               | Release-train metadata advances with shared helper usage in release and worktree tooling. | Dependency floors and stdlib helper consumers.                            |
| `di-effect-foundation`                                                           | Release-train metadata advances while retaining the py36+ compatibility boundary.         | Package metadata and portability checks.                                  |
| [`di-effect-contracts`](../../../packages/di-effect-contracts/README.md)         | Release-train metadata advances with the shared governance baseline.                      | Dependency floors and contract package metadata.                          |

---

## Highlights

### Architecture

- Decision-record authority now flows through registry-backed ADR/DEC families, generated indexes,
  dependency maps, coverage matrices, changelog projections, review reports, and transaction-backed
  update helpers.
- OpenSpec and architecture docs converge around the current control-plane, command-plane,
  runtime-readiness, and document-lifecycle specs.

### Quality

- Hosted CI, GitLab-local, pre-push, docs, gitleaks, shfmt, markdown, and Python 3.6 portability
  lanes were hardened against the failures found during convergence.
- Decision tests now seed the same decision-family registry used by production discovery.

### Performance

- Chronicle coordination payloads are bounded, and explicit compaction support makes large
  file-backed coordination state cheaper to inspect and repair.
- Task-worktree create avoids implicit MCP client sync and MCP venv preparation unless explicitly
  requested.

### Documentation

- Onboarding, release, architecture, runbook, package metadata, generated registry, and OpenSpec
  documentation now align with the tracked local-first operator workflow.
- Local-only generated catalog navigation residue is excluded from docs builds to prevent stale
  ignored files from producing release warnings.

## Installation

### Release Artifacts

```bash
python -m pip install var/artifacts/packages/di-effect-core/di_effect_core-0.4.0-py3-none-any.whl
```

### Package Index

```bash
python -m pip install --index-url <your-package-index-url> "di-effect-core[all]==0.4.0"
```

Repo-local editable installs remain valid for local development, but they are not the release or
deployment surface.

## Migration

- No runtime API migration is required for callers already on `0.3.1`.
- Operators should use explicit MCP flags when a task worktree needs repo-local MCP client sync or
  MCP venv preparation.
- Closeout sweeps now distinguish retained, preserved, dirty, and residual task worktrees; clean
  unlanded residual worktrees require an explicit preservation-only retirement.

## Documentation

- [CHANGELOG.md](../../../CHANGELOG.md)
- [Release Hub](README.md)

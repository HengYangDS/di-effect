---
subject: di-effect:reference:release:release-notes-v0.3.1
role: history
state: canonical
relations:
  part_of: README.md
---

# Release Notes - di-effect v0.3.1

- **Status**: Draft
- **Last Updated**: 2026-04-18
- **Release Date**: 2026-04-18
- **Git Tag**: v0.3.1
- **Merge Commit**: Not recorded in this draft

## Overview

di-effect v0.3.1 is a convergence release focused on removing historical aliases, tightening runtime
contracts, and making the command-plane and environment setup paths explicit. The release keeps
local development centered on the `di-effect env ...` surface, makes IR emission mandatory for data
pipeline compile/export flows, and removes compatibility-only helper surfaces that had become second
authorities.

---

## Package impact summary

Package READMEs link back to the central release hub, so this table is the fast path when you need
package-scoped context without scattering release history back into package roots. Row order is
seeded from [CHANGELOG.md](../../../CHANGELOG.md); fill `Impact` and `Scan first` before publishing.

| Package                                                                          | Impact                                                                        | Scan first                                           |
| -------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- | ---------------------------------------------------- |
| `di-effect-tooling`                                                              | Major command-plane, work-tracking, host-env, and policy convergence.         | Environment setup, policy gates, control-plane docs. |
| [`di-effect-cli`](../../../packages/di-effect-cli/README.md)                     | Operator-facing command surfaces converge on canonical `di-effect ...` flows. | CLI runtime and command-plane registry.              |
| [`di-effect-data`](../../../packages/di-effect-data/README.md)                   | Pipeline compile/export always emits IR artifacts.                            | Pipeline DSL, IR envelope, artifact paths.           |
| [`di-effect-core`](../../../packages/di-effect-core/README.md)                   | DSL/runtime aliases removed in favor of canonical primitives.                 | `di.pure`, `di.use`, `flat_map`.                     |
| `di-effect-surface`                                                              | Source naming and session-scope contracts tightened.                          | API source and session-scope callers.                |
| [`di-effect-adapters`](../../../packages/di-effect-adapters/README.md)           | Adapter naming and resource-root aliases normalized.                          | External IO adapter configuration.                   |
| [`di-effect-orchestration`](../../../packages/di-effect-orchestration/README.md) | Orchestration naming and test matrix surfaces simplified.                     | Matrix and module parameter usage.                   |

---

## Highlights

### Architecture

- Removed compatibility-only aliases across DI, Effect, IO, resource roots, and work-tracking env
  helpers so callers use canonical modules and names directly.
- Made IR emission the only pipeline compile/export mode and removed the historical IR mode switch.

### Quality

- Policy and command-surface checks now enforce the canonical entrypoints and artifact-cache
  contracts that support the convergence release.

### Performance

- CLI runtime imports are deferred on non-CLI validation paths, reducing unnecessary framework load
  in minimal proof environments.

### Documentation

- Onboarding, runbook, README, and release docs converge on `di-effect env apply`,
  `di-effect env install`, and `di-effect env python --ensure` as the supported environment paths.

---

## Installation

### Release Artifacts

```bash
python -m pip install var/artifacts/packages/di-effect-core/di_effect_core-0.3.1-py3-none-any.whl
```

### Package Index

```bash
python -m pip install --index-url <your-package-index-url> "di-effect-core[all]==0.3.1"
```

Repo-local editable installs remain valid for local development, but they are not the release or
deployment surface.

---

## Migration

- Replace removed DI aliases with `di.pure` and `di.use`.
- Replace `Effect.bind` with `flat_map`.
- Replace `http_source` with `api_source`.
- Replace session-scope aliases with the canonical session-scope APIs.
- Use `di-effect env apply` for a full local convergence report and `di-effect env python --ensure`
  when another command needs the canonical interpreter path after enforcing the locked dev
  requirements proof.

---

## Documentation

- [CHANGELOG.md](../../../CHANGELOG.md)
- [Release Hub](README.md)

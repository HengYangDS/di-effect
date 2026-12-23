---
subject: di-effect:guides:onboarding:getting-started
role: how-to
state: canonical
relations:
  part_of: ../README.md
---

# Getting Started

Use this page to turn a fresh checkout into a first checked change. It is not a tour of the
repository. Each step below names the section of [CONTRIBUTING.md](../../../CONTRIBUTING.md) or of
the [repository README](../../../README.md) that holds the commands.

## Prerequisites

- Git for clone, branch, commit, and push operations.
- mise on `PATH`; it installs the pinned tools.

## Host Environment

Clone the repository, then follow the section "Set up" of
[CONTRIBUTING.md](../../../CONTRIBUTING.md). The installed packages supply the `di-effect` console
entrypoint.

## Consumer Installation

To use the packages without working on them, install them from a checkout as the section "Install"
of the [repository README](../../../README.md) describes.

## Proof Loop

Start narrow, then widen only when the change crosses a package boundary. The section "Check a
change" of [CONTRIBUTING.md](../../../CONTRIBUTING.md) gives the command for the tests of one
package, the two commands to run before a commit, and the sessions to run before you propose a
change to package code. A passing focused test does not replace the sessions.

## Finish

The section "Propose and land a change" of [CONTRIBUTING.md](../../../CONTRIBUTING.md) says how a
change is described, proved and landed.

## Recovery Stops

- Missing tool or import: repeat the two commands of "Set up".
- A check fails or its scope is unclear: read "Check a change" in
  [CONTRIBUTING.md](../../../CONTRIBUTING.md).
- Exact command form unclear: use the [command reference](../reference/runbook-registry.md).

## Environment Ownership

The supported Python line is 3.14 alone, the range `>=3.14,<3.15`, and it is the default development
interpreter. [`.config/mise/config.toml`](../../../.config/mise/config.toml) pins the three
interpreters and `uv.lock` the dependencies. The
[portability rationale](../../decisions/dr-0032-python-portability-boundary.md) explains the
boundary.

[Integration environment](../../../tools/integration/integration.env) holds the local values of the
integration stack; real credentials stay in their existing authoritative store.

## Next Reading

1. [Contributing](../../../CONTRIBUTING.md)
1. [Quick reference](../reference/quick-reference.md)
1. [Command reference](../reference/runbook-registry.md)

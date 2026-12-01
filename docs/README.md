---
subject: di-effect:docs:index
role: index
state: canonical
relations:
  part_of: ../README.md
---

# Documentation

This directory holds the guides, the architecture pages, the decision records and the release notes
of di-effect. For what di-effect is and how to install it, read the
[repository README](../README.md). To change the code, read [CONTRIBUTING.md](../CONTRIBUTING.md).

Some pages here still name commands and packages that have left the repository.
[CONTRIBUTING.md](../CONTRIBUTING.md) lists the commands that work.

## Guides

| Area                                                    | What it covers                                                                                                                    |
| ------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| [Usage](guides/usage/README.md)                         | Code examples, application patterns, a migration guide and enterprise positioning.                                                |
| [Data platform](guides/data-platform/README.md)         | The pipeline DSL, connectors, orchestration adapters, point-in-time and change-data-capture pipelines, governance and operations. |
| [Performance](guides/perf/README.md)                    | Benchmarks, resource-limit tuning and troubleshooting.                                                                            |
| [Reference](guides/reference/README.md)                 | The quick reference, the developer cheat sheet, the glossary, the testing strategy and the command reference.                     |
| [Getting started](guides/onboarding/getting-started.md) | A walkthrough of a first change; the setup steps are in [CONTRIBUTING.md](../CONTRIBUTING.md#set-up).                             |

## Design

- [Architecture](architecture/README.md): the package layers, the type system, the module map, and
  lifecycle and diagnostics.
- [Decision records](decisions/README.md): one record for each design decision, with its reasons.
- [Research](research/README.md): the studies behind decisions. A study gathers evidence, compares
  options and recommends; it sets no requirement.

## Releases

- [Release hub](operations/release/README.md): what a release consists of, and the entry page for
  the release notes.
- Release notes: [0.5.0](operations/release/release-notes-v0.5.0.md),
  [0.4.0](operations/release/release-notes-v0.4.0.md),
  [0.3.1](operations/release/release-notes-v0.3.1.md) and
  [0.3.0](operations/release/release-notes-v0.3.0.md).

## Elsewhere in the repository

- [Packages](../packages/README.md): what each of the nine packages owns.
- [Examples](../examples/README.md): the runnable examples and their catalog.
- [Tests](../tests/README.md): the layout of the test tree.
- [Resources](../resources/README.md) and [tools](../tools/README.md): resource packs, and Compose
  files for local service stacks.
- [OpenSpec specs](../openspec/specs/README.md): the accepted requirements.
  [Contributing](../CONTRIBUTING.md#propose-and-land-a-change) describes the files of a Change.

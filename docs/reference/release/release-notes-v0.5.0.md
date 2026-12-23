---
subject: di-effect:reference:release:release-notes-v0.5.0
role: history
state: canonical
relations:
  part_of: README.md
---

# Release Notes - di-effect v0.5.0

- **Release Date**: 2026-12-01
- **Git Tag**: v0.5.0

## Overview

di-effect v0.5.0 is a breaking release. It narrows the repository to its product: nine packages for
Python 3.12, 3.13 and 3.14, a dependency-injection container with an effect algebra and a
data-platform kit built on it. Six of the fifteen distributions of 0.4.0 and 340 of the 359
`di-effect` commands leave, Windows is no longer supported, and the clients of backends move into
`di-effect-adapters`.

[CHANGELOG.md](../../../CHANGELOG.md) lists every change in its section `0.5.0`. Its
`Package impact summary` gives each package's changes in a few lines, and each sub-heading marked
`Breaking` names what a user of 0.4.0 has to change and what to use instead.

## What To Check First

| If you use                                             | Read in the changelog                                                                                |
| ------------------------------------------------------ | ---------------------------------------------------------------------------------------------------- |
| a removed distribution or one of its extras            | `Breaking: distributions` and `Breaking: extras`                                                     |
| the `di-effect` command                                | `Breaking: the di-effect command`                                                                    |
| an import of a moved or removed module or name         | `Breaking: module paths` and `Breaking: names removed from modules that stay`                        |
| Python before 3.12, Pydantic 1 or Windows              | `Breaking: Python and Pydantic` and `Platforms, dependencies and the repository`                     |
| scopes, providers, errors or hooks of `di-effect-core` | `Breaking: resolution, scopes and argument checks` and `Breaking: errors, hooks and runtime helpers` |
| pipeline metadata, the IR or its export                | `Breaking: pipeline metadata, IR and export` and `Breaking: metadata keys`                           |
| the DolphinDB script runner                            | `Breaking: the DolphinDB script runner`                                                              |
| the FTP, SFTP, HTTP, SQLite, Kafka or RabbitMQ clients | the entries of `di-effect-adapters` and `di-effect-data` in the `Package impact summary`             |
| the catalog or lineage code                            | `Breaking: catalog and lineage`                                                                      |
| the OpenTelemetry plugin                               | `Fixed`                                                                                              |
| resource identifiers of the example pack               | `Breaking: resource identifiers of the example pack`                                                 |
| paths with backslashes                                 | `Breaking: backslashes in paths`                                                                     |
| a service stack under `tools/` or its data             | `Repository content` and `Platforms, dependencies and the repository`                                |

## Platforms And Supply

- Python 3.12, 3.13 and 3.14 on macOS (arm64) and Linux (arm64 and x86-64). The proof of this
  release ran on macOS (arm64).
- `uv.lock` holds the newest stable release that the declared ranges admit together, read on
  2026-12-01 with third-party releases held for 24 hours. Three OpenTelemetry packages that the
  stable SDK and OTLP exporter pin exactly (`opentelemetry-semantic-conventions`,
  `opentelemetry-exporter-http-transport` and `opentelemetry-exporter-otlp-common`) publish only
  beta versions, and the lock holds those.
- The service stacks name each image by tag and digest; the changelog lists them. Every service test
  passed on these images, OpenMetadata 2.1.1 with Elasticsearch 9.5.7 and DolphinDB v3.00.6 among
  them.

Three parts of the supply are not at their newest release, on purpose:

- **Twelve Python packages, held by the caps of the packages that depend on them.** dbt 1.x
  (`dbt-adapters`, `dbt-common` and `dbt-core`) and `metricflow`, which `dbt-core` requires, cap
  `agate`, `deepdiff`, `mashumaro`, `more-itertools`, `pathspec` and `protobuf`, and so hold
  `grpcio-health-checking`, whose newest release needs `protobuf` 7; `dbt-core` 2.0 exists only as a
  release candidate, which the lock refuses. Prefect caps `fastapi` and `python-slugify`, Dagster
  caps `coloredlogs` and `watchdog`, and `botocore`, `dbt-common`, `metricflow` and Prefect cap
  `python-dateutil` below 3. Each moves when the packages that cap it admit a newer release;
  `uv tree --outdated --universal --frozen` lists them.
- **DolphinDB image.** The stacks use `v3.00.6`, the newest server published for arm64. `v3.00.6.4`
  is published for amd64 alone.
- **The `mise-action` step of the hosted pipeline.** ETHOS generates the pipeline, and its release
  0.2.0-beta.12 pins `jdx/mise-action` v5.2.7; v5.4.0 is the newest. The pin moves with the next
  ETHOS release that this repository binds.

## Installation

The release carries the wheel and the source distribution of each of the nine packages. Each package
requires the other di-effect packages it depends on at 0.5.0 or later, and the release publishes
them as its assets, not to a package index, so install the wheels of every di-effect package you
need on one command line, for example:

```bash
python -m pip install di_effect_core-0.5.0-py3-none-any.whl \
  di_effect_stdlib-0.5.0-py3-none-any.whl di_effect_adapters-0.5.0-py3-none-any.whl \
  di_effect_data-0.5.0-py3-none-any.whl
```

A source distribution does not install: a wheel built from it cannot reach the `LICENSE` and
`NOTICE` files that the manifests include from the repository root. Build the packages from the
source tree instead (`uv build --all-packages --sdist --wheel`).

## Documentation

- [CHANGELOG.md](../../../CHANGELOG.md)
- [Release Hub](README.md)
- [Packages](../../../packages/README.md)

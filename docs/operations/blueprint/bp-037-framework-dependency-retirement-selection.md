---
Status: active
Date: 2026-06-08
---

# Framework Dependency Retirement And Selection

- **Status**: Active
- **Last Updated**: 2026-06-08
- **Reference map**: [Blueprint Index](README.md)
- **Terminal authority**:
  [BP-035 Terminal Architecture Canonical
  Blueprint](bp-035-terminal-architecture-canonical-blueprint.md)

## Purpose

This blueprint fixes the repository framework and dependency-selection posture for the Python 3.12+
terminal epoch. It is a retirement and admission matrix, not a framework catalog.

The ruling is:

```text
Dependency files are projections.
Frameworks enter by role membrane.
Repo-owned contracts, IR, effects, evidence, and Chronicle own meaning.
```

---

## Active Floors And Authorities

| Subject             | Authority                                                                 | Ruling                                                                 |
| ------------------- | ------------------------------------------------------------------------- | ---------------------------------------------------------------------- |
| Python runtime      | root `pyproject.toml` `tool.di_effect.python` and package metadata gates  | Python `>=3.12,<3.15`; no pre-3.12 compatibility surfaces              |
| host environment    | `pixi.toml`, `pixi.lock`, and `di-effect env ...`                         | Pixi is the tracked host-env substrate                                 |
| root `uv` posture   | `pyproject.toml` `tool.uv`                                                | root is not a uv-managed project environment                           |
| requirements files  | `.config/requirements/**` plus package `requirements.txt` projections     | generated or package projection files; no manual dependency authority  |
| optional groups     | `pyproject.toml` `tool.di_effect.optional_requirements_groups`            | resolver and proof lanes, not architecture admission authority         |
| framework membranes | `di_effect_contracts.repo.providers.frameworks` plus provider-bound specs | admission requires role, proof, deletion target, fallback, and exit    |
| config formats      | ADR-021, CLI config precedence, format-selection policy                   | TOML/JSON/.env by repo contract; YAML only when tool-bound             |
| quality semantics   | repo-owned `QualityCheckIR` and data-platform contracts                   | GX, Soda, and Pandera are optional probes, not semantic quality owners |

---

## Retirement Rules

1. Pre-3.12 runtimes, retired pydantic major lines, compatibility backports, alias shells,
   forwarding wrappers, and historical split-lanes are retired unless a live spec names an active
   exception.
1. Package or root `requirements*.txt` files must be generated projections or package-local install
   compatibility surfaces. They must not become an independent version authority.
1. A framework in an optional requirements group is only resolver evidence. It is not current
   runtime support and not a terminal architecture decision.
1. A framework becomes selected only after a role membrane records owner, role, inputs, outputs,
   proof obligations, deletion target, fallback, warm alternate, cold exit, performance note, and
   token-budget note.
1. Frameworks that want to own subject identity, dependency policy, workflow truth, quality meaning,
   config truth, evidence judgment, or Chronicle memory are rejected or demoted.

---

## Configuration Matrix

| Need                                    | Canonical path                                                                 | Non-authority / rejected path                                                           |
| --------------------------------------- | ------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------- |
| repo policy and human-authored settings | TOML under `.config/tooling/repo/**`, package policy TOML, or `pyproject.toml` | YAML or JSON as human-authored policy without a tool mandate                            |
| machine generated maps and locks        | JSON under explicit format-selection allowlist                                 | ad hoc JSON outside allowlist                                                           |
| CLI shared config                       | `--config`, `--config-section`, env, and defaults through command kernels      | per-command no-op config flags or parser-local config semantics                         |
| runtime environment templates           | `.config/env/**/.env.*.example` plus local ignored overrides                   | checked-in secrets or provider-specific hidden config                                   |
| Python config objects                   | `attrs.frozen` typed values, stdlib parsers, and repo loaders                  | custom DSLs, bespoke YAML loaders, or stringly typed dict authority                     |
| public boundary validation              | Pydantic 2 optional validation lane when schema/public API value is proven     | retired pydantic major lines, eager pydantic imports in core, or model classes as truth |
| application/runtime settings libraries  | `pydantic-settings` only after a named role membrane proves edge-setting need  | treating settings libraries as core config, policy, or DI authority                     |

`pydantic-settings` is therefore not a core substrate. It is a possible edge settings provider for
apps, services, adapters, or operator-facing runtime settings if a governed slice proves that the
existing CLI/env/TOML/JSON layering is insufficient. Until then, it stays out of core and out of
semantic authority.

---

## Pydantic Position

| Surface                         | Position                                                                    |
| ------------------------------- | --------------------------------------------------------------------------- |
| Retired pydantic major lines    | not admitted as terminal support                                            |
| Pydantic 2                      | optional validation and public-boundary modeling lane                       |
| Pydantic in core imports        | forbidden unless isolated behind the optional dependency boundary           |
| Pydantic models as domain truth | rejected; repo contracts and IR own meaning                                 |
| Pydantic settings               | candidate provider for edge runtime settings, subject to membrane admission |

Pydantic remains optional because the core must import and execute without validation framework
availability, and because many repo subjects are better represented as `attrs.frozen` values,
contracts, IR, or generated schemas.

---

## `attrs` And Dataclasses

`attrs` remains the preferred value-object framework for repository runtime contracts because the
codebase already uses `attrs.frozen`, converters, validators, slots, and post-init normalization
heavily. It removes meaningful boilerplate without adding a rival semantic center.

Use dataclasses only when the slice explicitly needs stdlib-only bootstrap safety or an external
interface requires dataclass semantics. Do not introduce a package-local split where some subjects
use dataclasses and adjacent subjects use `attrs` for the same kind of value object.

---

## Data Quality Tool Position

| Tool or concept        | Terminal role                                                   |
| ---------------------- | --------------------------------------------------------------- |
| `QualityCheckIR`       | repo-owned quality meaning, checks, thresholds, evidence refs   |
| CEL                    | small predicate front end for portable policy and quality rules |
| DolphinDB / SQL checks | target execution mechanisms after adapter proof                 |
| Polars / Python checks | local proof and compute handlers                                |
| Great Expectations     | optional probe/projection only                                  |
| Soda                   | optional probe/projection only                                  |
| Pandera                | optional dataframe-schema probe when a slice proves local value |

Great Expectations, Soda, and Pandera should be retired from any position that implies semantic
quality ownership. Keeping them in resolver lanes is acceptable only when tests or examples need to
prove adapter compatibility; production quality meaning stays in repo-owned contracts and evidence.

---

## Requirements File Interpretation

Multiple requirements files exist because the repository supports several projection surfaces:

1. package-local install compatibility;
1. generated dev and optional proof lanes;
1. CI bootstrap and lock projections; and
1. optional resolver profiles for integration compatibility.

That is not itself the problem. The problem would be split authority. The terminal rule is:

```text
pyproject/package metadata or owner registry
  -> generated requirements or lock projection
  -> install/proof lane
```

A requirements file that cannot name its source authority and regeneration command is a retirement
candidate.

---

## Admission Checklist

Before a framework moves from candidate or resolver lane to selected support, the change must
provide:

1. role membrane record;
1. owner package and subject owner;
1. inputs, outputs, and effect boundary;
1. config boundary and dependency group;
1. proof command and evidence ref;
1. deletion target for local or older mechanism;
1. fallback, warm alternate, and cold exit;
1. performance or DX note when relevant; and
1. agent/token-budget note when agents consume the surface.

No checklist, no promotion.

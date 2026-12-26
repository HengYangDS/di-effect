# Design

## Context

`.config/mise/config.toml` pins python 3.14.11, uv 0.13.15, gitleaks 8.30.1 and
`github:HengYangDS/ethos` 0.2.0. `.config/mise/mise.lock` locks those tools with provenance.
`uv.lock` holds no outdated package. `openspec/config.yaml` carries the artifact rules.

## Goals / Non-Goals

**Goals:**

- The ETHOS pin names 0.3.0-beta.1 and the lock holds the 0.3.0-beta.1 archives for the declared
  platforms with provenance.
- uv names 0.14.0.
- `openspec/config.yaml` carries the new shared design rule on derived measures.

**Non-Goals:**

- Moving the Python line, gitleaks pin or CI image.
- Changing any command, output or package behaviour.

## Decisions

### 1. One Change for the pin, the shared rule and the uv move

R-68 moves the pin at once; the uv upgrade and the shared rule join the same repository Change so
this repository sees one landing.

### 2. The shared rule arrives through repair-paradigm

The rule's semantic owner is ETHOS; this repository takes it as the shared rule text rather than
hand-writing its own.

## Risks / Trade-offs

- A new ETHOS release or uv version can change behaviour the suite relies on -> the Change lands
  only after `mise run check`, readiness and the full proof pass on the lane head. If a supply
  upgrade adds a gap, the pin move lands first and the upgrade is split into its own Change.

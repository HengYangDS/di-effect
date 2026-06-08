# Delta for provider-boundaries

---

## ADDED Requirements

### Requirement: Framework Selection Uses Retirement Matrix

Framework and dependency selection MUST use the active framework dependency retirement matrix before
promoting a package, optional group, config library, quality tool, settings framework, requirements
projection, or provider runtime to selected support. Optional requirements groups and generated
requirements files MUST remain resolver or install projections until a role membrane and proof
closure promote the framework.

#### Scenario: optional groups do not imply framework admission

- GIVEN `pyproject.toml` lists optional requirement groups for orchestration, governance, database,
  data engineering, quality, AI, or integration compatibility
- WHEN docs, specs, command output, or implementation plans describe framework support
- THEN they MUST distinguish resolver lane, probe, target role, pilot, and current implemented
  support
- AND an optional group entry MUST NOT be treated as selected architecture support without a role
  membrane, deletion target, proof evidence, fallback, warm alternate, and cold exit

#### Scenario: configuration frameworks stay at the edge

- GIVEN a runtime or adapter needs environment, TOML, JSON, `.env`, secret, or settings handling
- WHEN maintainers select a configuration framework or settings library
- THEN repo-owned config precedence, typed contracts, and TOML/JSON/.env loader boundaries MUST
  remain authoritative
- AND Pydantic Settings, dynaconf, YAML loaders, or provider-native config systems MUST stay edge
  providers unless a role membrane proves a narrower need

#### Scenario: quality tools remain probes below repo-owned quality meaning

- GIVEN a data-quality slice evaluates Great Expectations, Soda, Pandera, SQL checks, DolphinDB
  checks, Polars checks, or CEL predicates
- WHEN the slice claims quality support
- THEN `QualityCheckIR`, dataset or feature contracts, thresholds, evidence refs, and Chronicle
  candidate boundaries MUST own quality meaning
- AND external quality tools MUST be probes, projections, or execution handlers rather than semantic
  quality authority

#### Scenario: requirements files are projections

- GIVEN a package-local `requirements.txt`, `.config/requirements/**` file, lockfile, or optional
  proof lane is created or updated
- WHEN maintainers review dependency authority
- THEN the file MUST name or derive from its source authority, such as package metadata,
  `pyproject.toml`, or an owner registry
- AND manually edited requirements versions without a regeneration path MUST be treated as
  retirement candidates

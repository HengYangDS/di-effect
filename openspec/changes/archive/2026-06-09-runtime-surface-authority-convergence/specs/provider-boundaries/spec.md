## MODIFIED Requirements

### Requirement: Framework Selection Uses Retirement Matrix

Provider-boundary governance MUST classify requirements files, config mechanisms, Python
value-object models, and framework dependencies through versioned authority records without turning
provider libraries into semantic authority for repo-owned meaning.

#### Scenario: dependency and config authority records classify provider posture

- GIVEN maintainers need to classify a requirements file, config mechanism, Python value-object
  model, or framework dependency
- WHEN the classification affects selected support, edge provider admission, or retirement posture
- THEN the classification MUST be representable as a versioned dependency/config authority record
- AND requirements projection records MUST name a non-requirements source authority and regeneration
  command
- AND config authority records MUST encode TOML, JSON, YAML, `.env`, `attrs.frozen`, dataclass,
  current Pydantic, or `pydantic-settings` posture without making the provider semantic authority
- AND framework admission records MUST keep the current Pydantic family optional by default,
  `pydantic-settings` edge-only, and Great Expectations plus Soda below repo-owned quality meaning

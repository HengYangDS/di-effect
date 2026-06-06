# Delta for document-lifecycle

---

## MODIFIED Requirements

### Requirement: DocOS Registry Preserves Subject Authority Metadata

The DocOS registry MUST preserve optional subject-authority relation metadata as registry-owned
document metadata, and generated discovery artifacts MUST treat those fields as projections rather
than independent authority.

#### Scenario: registry rendering keeps relation fields optional

- GIVEN a synchronized registry document row contains optional relation list fields
- WHEN the registry TOML renderer emits `docs/_meta/registry.toml`
- THEN list relation fields MUST be rendered as TOML arrays
- AND absent or empty optional relation fields MUST NOT be emitted as empty string fields

#### Scenario: registry rendering remains formatter-stable

- GIVEN a synchronized registry document row contains a relation list whose one-line TOML assignment
  exceeds the tracked TOML column width
- WHEN the registry TOML renderer emits `docs/_meta/registry.toml`
- THEN the relation list MUST be rendered as a multiline TOML array compatible with the tracked TOML
  formatter
- AND `di-effect docs sync registry --check` MUST agree with the formatted tracked registry output

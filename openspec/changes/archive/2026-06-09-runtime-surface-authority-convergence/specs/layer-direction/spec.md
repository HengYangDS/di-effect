## MODIFIED Requirements

### Requirement: Governed Runtime Capabilities Use Canonical Owners Directly

Layer-direction governance MUST keep removed compatibility namespaces absent from active package
sources, public imports, and README examples while routing runtime ownership to Python stdlib,
direct third-party dependencies, or concrete `di_effect_*` package modules.

#### Scenario: removed compatibility namespaces remain absent

- GIVEN Python 3.12 is the runtime floor
- WHEN maintainers add package sources, public imports, or README examples
- THEN removed compatibility namespaces MUST remain absent
- AND runtime ownership MUST stay with Python stdlib, direct third-party dependencies, or concrete
  `di_effect_*` package modules

## MODIFIED Requirements

### Requirement: Strict Ruff Modernization Respects Python 3.12 Epoch

Strict Ruff modernization MUST enforce Python 3.12-safe improvements without carrying retired
runtime floor syntax exclusions.

#### Scenario: default Python quality rejects retired typing annotation syntax

- GIVEN the repository runtime floor is Python 3.12
- AND a governed active Python source file uses annotation-only `typing.List`, `typing.Dict`,
  `typing.Tuple`, `typing.Set`, `typing.Optional`, `typing.Union`, or `# type:` comments where a
  native annotation can express the type
- WHEN the default Ruff lint lane runs for that file
- THEN the lane MUST require Python 3.12-native annotation syntax
- AND the source MUST be quality-complete only after the retired annotation form is replaced

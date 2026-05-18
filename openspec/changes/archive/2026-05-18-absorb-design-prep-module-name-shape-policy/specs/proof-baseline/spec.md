## ADDED Requirements

### Requirement: Module-Layout Name Shape Rejects Suffix-Heavy Library Stems

The module-layout proof gate MUST use tracked name-shape policy to reject governed library modules
whose flat stems exceed configured suffix-chain limits.

#### Scenario: targeted library module exceeds name-shape limits

- GIVEN the module-layout schema enables `name_shape` for `library` context
- AND a changed-only or explicit-target module-layout scan includes a governed library module whose
  stem exceeds the configured token or character limit
- WHEN module-layout proof evaluates that file
- THEN the proof MUST report the module name as suffix-heavy
- AND the message MUST direct maintainers toward a semantic subpackage, owner slice, or role
  membrane

#### Scenario: full scans respect targeted-only policy

- GIVEN the module-layout schema sets `name_shape.targeted_only = true`
- WHEN module-layout proof performs a full scan
- THEN suffix-heavy name-shape findings MUST NOT be emitted solely because historical untouched
  modules exist

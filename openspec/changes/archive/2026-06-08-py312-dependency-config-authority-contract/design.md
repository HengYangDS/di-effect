# Design: Py312 Dependency Config Authority Contract

## Decision

Represent dependency/config selection as three small contract records:

- `RequirementsProjectionAuthorityRecord`
- `ConfigFormatAuthorityRecord`
- `FrameworkDependencyAdmissionRecord`

The records live in `di-effect-contracts` because they are shared authority shapes. Tooling,
architecture capsules, and proof checks can consume them without each surface inventing its own
schema.

## Boundaries

- The records validate declarations only. They do not resolve packages, parse pyproject files,
  inspect lockfiles, or mutate configuration files.
- The framework record composes the existing `FrameworkRoleMembrane` instead of duplicating the role
  membrane schema.
- Resolver-lane or optional-probe presence does not imply selected support.
- Selected support requires role membrane evidence plus dependency group, config boundary, proof
  command, and evidence ref.

## Selection Rules

- Requirements and lock files are projections. A projection must name a non-requirements source
  authority and regeneration command.
- Human-authored repo policy config uses TOML. JSON is limited to explicit generated or tool-native
  machine maps. YAML requires a tool mandate.
- `attrs.frozen` remains the default Python value-object contract. Dataclasses require stdlib
  bootstrap or external-interface need and must not split adjacent `attrs.frozen` subjects.
- version-suffixed optional Pydantic is retired. Pydantic is optional unless a governed promotion
  change proves it.
- `pydantic-settings` is not a core substrate and selected support requires proven edge-setting
  need.
- Great Expectations and Soda stay resolver/probe only; external quality tools must not own quality
  meaning.

## Agent And Token Posture

The contract is intentionally narrow and JSON-projectable. Agents can inspect compact records
instead of reloading BP-037, pyproject groups, and framework prose each time they need to decide
whether a framework has actually been admitted.

# Layer Direction Specification

---

## Purpose

Static layer direction and allowed dependency edges.

---

## Requirements

### Requirement: Governed Runtime Capabilities Use Canonical Owners Directly

Layer-direction governance MUST keep every internal import in active package sources, public
imports, and README examples resolved to a workspace package under `packages/`, while routing
runtime ownership to Python stdlib, direct third-party dependencies, or concrete `di_effect_*`
package modules.

#### Scenario: governed surface reuses the canonical owner directly

- GIVEN a governed runtime capability is owned by a concrete module such as
  `di_effect_core.runtime.maps.backend`, or by the standard library such as `asyncio.to_thread`,
  which runs a synchronous provider of the asynchronous injector in a worker thread
- WHEN another governed package, script, tool, or example surface needs that capability
- THEN it MUST call the canonical owner surface directly
- AND it MUST NOT add a second shared passthrough wrapper that only forwards parameters unchanged
- Acceptance: tests/unit/repository/test_layer_direction.py::test_a_forwarding_wrapper_is_reported

#### Scenario: governed package metadata declares direct dependencies

- GIVEN a governed package imports a third-party runtime dependency directly
- WHEN package dependency proof evaluates package metadata
- THEN that package MUST declare the raw provider dependency directly
- AND no retired forwarding package MAY own the dependency on its behalf
- Acceptance:
  tests/unit/repository/test_layer_direction.py::test_every_static_third_party_root_is_declared

#### Scenario: same-module wrapper chains still resolve to the canonical authority

- GIVEN one repo-local module defines a passthrough wrapper that calls another wrapper in the same
  module
- AND the chain ultimately resolves to a governed canonical runtime authority
- WHEN repository validation evaluates that module
- THEN each wrapper in the chain MUST be treated as targeting the same canonical authority
- AND any retained alias in that chain MUST remain explicit in the tracked exception allowlist
- Acceptance:
  tests/unit/repository/test_layer_direction.py::test_a_wrapper_chain_resolves_to_one_authority

#### Scenario: removed compatibility namespaces remain absent

- GIVEN Python 3.14 is the runtime floor
- WHEN maintainers add package sources, public imports, or README examples
- THEN every `di_effect_*` import root MUST be one of the workspace packages declared under
  `packages/`
- AND runtime ownership MUST stay with Python stdlib, direct third-party dependencies, or concrete
  `di_effect_*` package modules
- Acceptance:
  tests/unit/repository/test_layer_direction.py::test_every_internal_import_root_is_a_workspace_package

### Requirement: Import Direction Follows Declared Contracts

`Layer` MUST name only the semantic layers inside `di-effect-core`. Static imports between packages,
and between the core layers, MUST follow import contracts declared in the repository, and an import
outside them MUST fail the static check. Every internal `di_effect_*` import MUST name a workspace
package.

#### Scenario: Core semantic layers remain explicit

- GIVEN a dependency rule inside `di-effect-core`
- WHEN maintainers evaluate layer direction
- THEN the rule MUST use the accepted Layer 0-4 semantic model, with its rationale in DR-0002
- AND package or tool surfaces MUST NOT redefine those semantic layers
- Acceptance:
  tests/unit/repository/test_layer_direction.py::test_the_core_layers_are_the_five_of_dr_0002

#### Scenario: an undeclared package import fails

- GIVEN a module in one package imports another internal package
- WHEN no declared import contract allows that edge
- THEN the static check MUST fail and name the importing module and the imported package
- Acceptance: tests/unit/repository/test_layer_direction.py::test_an_undeclared_package_import_fails

#### Scenario: an import of a retired package fails

- GIVEN a module imports a `di_effect_*` root that is not one of the workspace packages
- WHEN the static check runs
- THEN the check MUST fail and name the import
- Acceptance:
  tests/unit/repository/test_layer_direction.py::test_an_import_root_outside_the_workspace_packages_fails

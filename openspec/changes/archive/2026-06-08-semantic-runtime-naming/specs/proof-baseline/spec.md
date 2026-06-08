## MODIFIED Requirements

### Requirement: Module-Layout Governance Preserves Bootstrap Fidelity And Owner Boundaries

The module-layout governance toolchain MUST treat sanctioned Python bootstrap preambles as governed
setup rather than generic structure debt, MUST keep module-layout-governed Python files owned by
module-layout normalization, and MUST route proof-shared test fixture modules through a dedicated
fixture context that enforces public/private section placement.

#### Scenario: underscore test helpers use proof-shared fixture ownership

- GIVEN a governed Python file matches `tests/_*.py` or `tests/**/_*.py`
- WHEN module-layout proof resolves that file
- THEN the file MUST resolve through the dedicated `test_fixture` context rather than the generic
  `test` context
- AND public shared fixture functions or classes MUST live in `Public API`
- AND `Private Helpers` MUST remain private-only for that file

#### Scenario: test package boundaries outrank underscore fixture targeting

- GIVEN a governed Python file matches `tests/**/__init__.py`
- WHEN module-layout proof resolves that file
- THEN the file MUST resolve through `package_boundary`
- AND underscore fixture targeting MUST NOT turn package boundaries into executable test fixture
  modules

#### Scenario: test-fixture rebuilds remain formatter-stable

- GIVEN a governed test-fixture module has formatter-owned import groups or adjacent top-level
  public helpers
- WHEN module-layout normalization scaffolds or rebuilds that file from AST structure
- THEN the rendered output MUST preserve formatter-stable import group gaps
- AND top-level definitions MUST keep formatter-stable spacing
- AND a subsequent module-layout rebuild dry run MUST report no canonical text drift

## RENAMED Requirements

### Requirement: Module-Layout Governance Preserves Bootstrap Fidelity And Owner Boundaries

- FROM: underscore test helpers use proof-shared support ownership
- TO: underscore test helpers use proof-shared fixture ownership
- Reason: The matched files are shared proof fixtures, doubles, or assertions rather than generic
  support surfaces.

- FROM: test package boundaries outrank underscore support targeting
- TO: test package boundaries outrank underscore fixture targeting
- Reason: The ownership rule is about fixture-context routing and package-boundary precedence, not
  a generic support context.

- FROM: test-support rebuilds remain formatter-stable
- TO: test-fixture rebuilds remain formatter-stable
- Reason: The rebuild guarantee applies to shared test fixture files governed by the `test_fixture`
  context.

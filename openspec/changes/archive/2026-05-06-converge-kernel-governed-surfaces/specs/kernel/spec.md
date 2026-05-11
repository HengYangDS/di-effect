# Delta for kernel

---

## ADDED Requirements

### Requirement: Kernel-Governed Surfaces Converge On Canonical Owners

The repository kernel MUST keep governed package, script, and test surfaces on concrete
package-owned owners instead of forwarding residue, script-local default coupling, or direct fixture
writes that bypass canonical helpers.

#### Scenario: boundary-only package root does not re-export implementation

- GIVEN a package or subpackage root exists only to mark a governed kernel boundary
- WHEN maintainers audit its `__init__.py`
- THEN the file MUST stay boundary-only
- AND it MUST NOT import or re-export sibling implementation symbols as active repository truth

#### Scenario: governed automation scripts share defaults through package owners

- GIVEN a governed automation script needs profile-backed defaults or a report-path contract that
  another workflow also consumes
- WHEN the script resolves those defaults
- THEN it MUST load tracked action-profile data from the script surface required by policy
- AND any reusable compatibility or cross-workflow default logic MUST live in a package-owned helper
  instead of a sibling script import
- AND canonical artifact families MUST continue to resolve through the shared artifact modules

#### Scenario: governed tests write TOML fixtures through canonical helpers

- GIVEN a governed test needs to materialize a TOML fixture that will be inspected by policy or
  runtime loaders
- WHEN the fixture is written to disk
- THEN the test MUST use the canonical TOML test helper surface
- AND direct TOML `Path.write_text(...)` fixture writes MUST be treated as kernel residue

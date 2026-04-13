# Delta for package-isolation

______________________________________________________________________

## ADDED Requirements

### Requirement: Governed Multi-File Concepts Own One Namespace

Governed library code MUST model one multi-file concept through one owned subpackage namespace
rather than through sibling prefix-family modules in the same directory.

#### Scenario: multi-file concept replaces prefix-family siblings with one namespace

- GIVEN a governed library concept has been split across multiple responsibility files
- WHEN maintainers touch or migrate that concept
- THEN the concept MUST live under `<concept>/`
- AND sibling modules named `<concept>_<role>.py` MUST not remain the steady-state structure for
  that concept
- AND responsibility modules such as `api.py`, `loading.py`, `validation.py`, `types.py`, or
  `_shared.py` MUST live inside the owned namespace

#### Scenario: package boundary stays declaration-only

- GIVEN a governed multi-file concept owns a subpackage namespace
- WHEN maintainers expose public imports for that concept
- THEN `<concept>/__init__.py` MUST remain boundary-only with `__all__ = []`
- AND callers MUST import concrete submodules such as `<concept>.api` or other explicit modules
- AND package-root symbol re-exports MUST not become the public surface

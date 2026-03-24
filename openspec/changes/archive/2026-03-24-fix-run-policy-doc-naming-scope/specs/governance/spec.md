# Delta for Governance

---

## ADDED Requirements

### Requirement: SSOT Naming Gate Scope

The `run_policy` document naming step MUST enforce naming rules only within the SSOT root configured for repository governance.

#### Scenario: Policy naming step runs against SSOT root

- GIVEN a policy execution that includes `check_doc_naming.py`
- WHEN `run_policy.py` builds the command arguments
- THEN it MUST pass `--root docs/ssot`
- AND the naming check MUST evaluate only the SSOT document surface

#### Scenario: Legacy docs outside SSOT do not block the SSOT naming lane

- GIVEN legacy documentation under `docs/` but outside `docs/ssot`
- WHEN the SSOT naming gate runs through `run_policy.py`
- THEN those files MUST remain outside the enforced scope
- AND the naming rule itself stays unchanged

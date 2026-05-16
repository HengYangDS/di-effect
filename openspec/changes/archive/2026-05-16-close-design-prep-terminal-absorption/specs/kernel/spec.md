# Delta for kernel

---

## MODIFIED Requirements

### Requirement: Current LTS Keeps P312 Preparation Non-Executable

Design-prep terminal accounting MUST keep P312 and post-LTS material deferred until a governed
activation gate changes the current implementation epoch.

#### Scenario: design-prep terminal account does not activate P312 material

- GIVEN design-prep terminal accounting finds post-LTS or P312 material
- WHEN the account is written under the current py36+ LTS epoch
- THEN the material MUST be marked deferred
- AND the current LTS runtime MUST NOT depend on Python 3.12-only syntax, package topology, or tool
  selections from that material

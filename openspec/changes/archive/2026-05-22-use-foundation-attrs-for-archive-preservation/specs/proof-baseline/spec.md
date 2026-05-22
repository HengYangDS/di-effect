# Delta for proof-baseline

---

## MODIFIED Requirements

### Requirement: Compat Import Governance Derives From Canonical Authority Policies

Repo-local compat import proof gates MUST derive governed raw-import bans and typing-backport
constraints from the canonical authority policies that own those decisions, rather than from a
second parallel compat-import policy catalog.

#### Scenario: archive preservation helpers use foundation attrs

- GIVEN the OpenSpec archive preservation helper needs immutable internal row objects
- WHEN portability import proof evaluates the helper
- THEN it MUST use `di_effect_foundation.runtime.attrs` instead of direct `dataclasses` imports
- AND hosted policy MUST fail if the helper bypasses the canonical foundation attrs wrapper

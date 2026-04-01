# Spec

---

## MODIFIED Requirements

### Requirement: Compatibility Capabilities Use One Canonical Authority

Governed compatibility capabilities MUST declare exactly one canonical shared authority and MUST
NOT add a second shared implementation surface outside the tracked owner paths or explicit wrapper
exceptions.

#### Scenario: redundant passthrough wrapper outside canonical ownership fails closed

- GIVEN the tracked compatibility-authority policy names a canonical module, symbol set, owner
  paths, and explicit wrapper exceptions for a governed capability
- WHEN a repo-local Python surface outside those owners introduces a passthrough wrapper to that
  canonical target
- THEN repository validation MUST fail
- AND the implementation MUST either call the canonical authority directly or register an explicit
  exception before landing

#### Scenario: same-module wrapper chains still resolve to the canonical authority

- GIVEN one repo-local module defines a passthrough wrapper that calls another wrapper in the same
  module
- AND the chain ultimately resolves to a governed canonical compatibility authority
- WHEN repository validation evaluates that module
- THEN each wrapper in the chain MUST be treated as targeting the same canonical authority
- AND any retained alias in that chain MUST remain explicit in the tracked exception allowlist

#### Scenario: declared non-compat authorities remain canonical without second wrappers

- GIVEN a governed compatibility capability is classified as `stdlib_same_name` or `local_shim` in
  the tracked policy
- WHEN maintainers evaluate helper ownership for that capability
- THEN the declared module MUST remain the only shared canonical authority for the capability
- AND repo-local callers MUST NOT add a second shared wrapper surface around it by default

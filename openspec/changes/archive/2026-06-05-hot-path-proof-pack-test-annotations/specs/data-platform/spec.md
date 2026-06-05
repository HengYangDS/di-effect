# Spec

---

## MODIFIED Requirements

### Requirement: Native Hot-Path Proof Pack Preserves Carrier Role Split

The data platform MUST represent native hot-path target proof as repo-owned contract records that
separate hot matrix publication semantics from carrier-specific runtime mechanisms.

#### Scenario: proof pack contract tests keep typed helper boundaries

- GIVEN native hot-path proof-pack contract tests build representative proof-pack and
  carrier-decision records
- WHEN strict quality gates inspect those helpers
- THEN helper return types MUST name the canonical proof-pack and carrier-decision record types
- AND the tests MUST NOT rely on untyped helper return boundaries to exercise proof-pack validation

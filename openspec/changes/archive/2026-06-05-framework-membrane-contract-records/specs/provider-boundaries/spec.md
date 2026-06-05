# Delta for provider-boundaries

---

## ADDED Requirements

### Requirement: Framework Role Membranes Use Shared Contract Records

Framework role membranes MUST use a shared versioned contract record before a selected framework is
used as provider, effect handler, compiler target, projection shell, proof tool, or front end.

#### Scenario: framework membrane record validates admission facts

- GIVEN a terminal architecture, proof pack, or provider-boundary slice records a selected framework
  role membrane
- WHEN the membrane is validated
- THEN the record MUST expose a schema version, membrane id, owner domain, owner package, owner ref,
  framework, role, role kind, support status, canonical inputs, runtime outputs, proof obligations,
  fallback path, warm alternate, cold exit substrate, forbidden ownership, deletion test,
  token-budget note, and performance note
- AND `current-lts` support status MUST require explicit promotion evidence refs
- AND unsupported role kinds or support statuses MUST fail validation

#### Scenario: terminal contract consumes canonical membrane type

- GIVEN the terminal architecture contract publishes selected framework membranes
- WHEN those rows are projected or validated
- THEN they MUST use the shared framework membrane contract rather than a terminal-local membrane
  record shape
- AND terminal rows MUST remain target-design until promotion evidence proves current support

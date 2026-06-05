# Official Surface Reuse Specification

---

## Purpose

Official OpenSpec CLI, schema, and template surfaces remain the semantic source of truth while
repo-local lifecycle extensions stay additive.

---

## Requirements

### Requirement: Official OpenSpec Surfaces Remain Primary

Repository OpenSpec automation MUST treat the official OpenSpec CLI as the semantic source of truth,
while repository-local checks, shared skills, templates, or closeout helpers may add policy
validation, compatibility rules, workflow acceleration, or historical-layout normalization without
redefining artifact lifecycle, schema semantics, or folder semantics.

#### Scenario: Official authoring surfaces are used first

- GIVEN a maintainer or agent needs artifact status or authoring instructions for a change
- WHEN they operate the OpenSpec workflow
- THEN they MUST use official surfaces such as `openspec status --change <slug> --json`,
  `openspec instructions <artifact> --change <slug> --json`, `openspec validate`, and
  `openspec archive`
- AND repo templates, tracked skills, or guidance extend rather than replace those commands

#### Scenario: Official schema and template surfaces stay primary

- GIVEN a maintainer needs to inspect schema resolution, schema validity, or template
  materialization for the tracked workflow
- WHEN they operate the OpenSpec workflow
- THEN they MUST use official surfaces such as `openspec schema which`, `openspec schema validate`,
  and `openspec templates --schema di-effect-spec-driven --json`
- AND repo-local schema files and generation guidance MUST remain additive extensions rather than
  alternate schema authorities

#### Scenario: Repo-local OpenSpec checks stay additive

- GIVEN a repo-local OpenSpec check or archive normalizer runs
- WHEN it evaluates a change or archive folder
- THEN it MUST validate repo-specific policy, compatibility, or residue cleanup only
- AND it MUST NOT redefine active or archived semantics or invent alternate capability locations

#### Scenario: Archived capability label conflicts with live taxonomy

- GIVEN an archived change contains a capability label not present in [`openspec/specs/`](../)
- WHEN taxonomy questions arise during maintenance
- THEN [`openspec/specs/`](../) MUST remain the source of truth for the live taxonomy
- AND the archived label is treated as historical evidence only unless the live registry declares an
  explicit alias

### Requirement: Official Surface Adoption Evidence Proves Additive Reuse

Repository official-surface reuse governance MUST retain evidence that repo-local OpenSpec helpers
call or validate against official OpenSpec surfaces rather than replacing their semantics.

#### Scenario: helper adoption evidence names the official surface

- GIVEN a repo-local helper claims support for an OpenSpec lifecycle, schema, template, or archive
  operation
- WHEN maintainers record adoption evidence for that helper
- THEN the evidence MUST name the official OpenSpec surface that remains authoritative
- AND it MUST explain which repo-local policy is additive

#### Scenario: adoption evidence rejects alternate authority

- GIVEN a repo-local helper produces results that differ from the official OpenSpec surface
- WHEN maintainers review official-surface reuse evidence
- THEN the official OpenSpec surface MUST remain the semantic authority
- AND any repo-local difference MUST be treated as additive policy, compatibility handling, or a bug
  requiring explicit OpenSpec review

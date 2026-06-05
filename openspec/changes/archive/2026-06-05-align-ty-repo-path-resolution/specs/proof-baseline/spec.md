# Delta for proof-baseline

---

## ADDED Requirements

### Requirement: Ty Proof Lanes Resolve Repository Runtime Paths

Repository `ty` proof lanes MUST statically resolve the same repository-local import roots that repo
command entrypoints expose at runtime.

#### Scenario: package-level ty resolves repo-local example imports

- GIVEN a governed package source file imports a repo-local `examples.*` module
- AND runtime entrypoints include the repo root in the repository Python path
- WHEN `di-effect repo check quality ty` targets the owning package or changed package batch
- THEN the generated `ty` command MUST include a static search path for the repo root
- AND the `examples.*` import MUST be resolved without adding forwarding modules or alias shells

#### Scenario: stable ty upgrades keep proof payload helpers type-checkable

- GIVEN stable `ty` reports stricter generic collection or dynamic payload diagnostics in governed
  proof-helper code
- WHEN package-level `di-effect repo check quality ty` runs for the affected package
- THEN the repair MUST narrow dynamic payload boundaries explicitly
- AND the repair MUST preserve existing rendering, ordering, and validation semantics

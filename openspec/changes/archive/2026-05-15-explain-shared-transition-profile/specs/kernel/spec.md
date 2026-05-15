# Delta for kernel

---

## MODIFIED Requirements

### Requirement: Gate A Profiles Are Statically Explainable

The kernel command plane MUST provide a static explanation surface for Gate A transition profiles so
users and agents can inspect profile-to-pack selection, proof and evidence declarations, and
unsupported runtime actions before executing observe or advise runtime commands.

#### Scenario: shared transition profile explanation supports both rails

- GIVEN a JSON profile already conforms to the shared `TransitionProfile` mapping fields
- AND the profile declares a governance or capability rail
- WHEN `di-effect repo transition explain-profile --profile <profile.json>` is invoked
- THEN the command MUST coerce the mapping through the shared `TransitionProfile` contract
- AND it MUST select current pack manifests through the transition pack catalog
- AND explicit `--pack <pack-id>` selection MUST disambiguate capability rail profiles
- AND missing, unknown, or ambiguous pack selection MUST be reported as diagnostics rather than
  guessed
- AND it MUST NOT scan files, execute proof commands, write evidence, write Chronicle rows, publish
  projections, mutate the target project, or persist provider state

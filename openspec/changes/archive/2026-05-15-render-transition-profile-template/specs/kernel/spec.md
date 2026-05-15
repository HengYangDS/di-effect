# Delta for kernel

---

## MODIFIED Requirements

### Requirement: Gate A Profiles Are Statically Explainable

The kernel command plane MUST provide a static explanation surface for Gate A transition profiles so
users and agents can inspect profile-to-pack selection, proof and evidence declarations, and
unsupported runtime actions before executing observe or advise runtime commands.

#### Scenario: pack profile templates are renderable without mutation

- GIVEN a current governance or capability pack id exists in the transition pack catalog
- WHEN `di-effect repo transition profile-template --pack <pack-id>` is invoked
- THEN the command MUST render a shared `TransitionProfile` JSON template to stdout
- AND the template MUST include profile id, rail, mode, root refs, subject refs, proof ids, command
  refs, evidence sink refs, allowed interventions, and selected pack metadata
- AND the template MUST be consumable by static `explain-profile` without requiring provider
  execution
- AND the command MUST NOT write files, scan project state, execute proof commands, write evidence,
  write Chronicle rows, publish projections, mutate the target project, or persist provider state

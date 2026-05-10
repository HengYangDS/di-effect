# Delta for control-plane-coordination

---

## MODIFIED Requirements

### Requirement: Hook Entrypoints Avoid Authority-Confusing Facades

Extensionless Git hook entrypoints MUST remain self-contained command surfaces and MUST NOT depend
on a public helper facade solely to load private hook runtime code.

#### Scenario: hook entrypoint bootstraps its own import path

- GIVEN an extensionless tracked Git hook entrypoint executes from the repository root
- WHEN it needs to import its private hook implementation
- THEN it MUST perform only the minimal local import-path bootstrap in the entrypoint
- AND it MUST call the private implementation directly
- AND the repository MUST NOT retain a public hook-loading facade for that purpose

#### Scenario: retired hook facade stays absent

- GIVEN repository facade-residue probes scan tracked hook and policy surfaces
- WHEN the probes look for the retired hook-loading facade pattern
- THEN they MUST find no live facade import or wrapper path
- AND hook command-plane validation MUST still pass

### Requirement: Generated IDE State Refreshes Git-Observed Metadata

Generated IDE settings sync MUST refresh the Git index after writing tracked settings so governance
checks in the same run observe current file metadata.

#### Scenario: IDE sync write refreshes Git index

- GIVEN the IDE settings sync command writes a tracked settings file
- WHEN the write completes
- THEN the runtime MUST refresh the Git index for the written path
- AND subsequent changed-scope checks MUST see current metadata without requiring manual Git refresh
  commands

### Requirement: Local Runtime Residue Uses Registered Var Subjects

Hook runtime cache and lock files MUST be written under registered `var/` subjects so pre-policy
hook activity cannot recreate noncanonical runtime trees.

#### Scenario: hook runtime state uses canonical var path

- GIVEN a hook runtime needs cache or lock state before the full policy profile starts
- WHEN it computes the runtime state path
- THEN the path MUST resolve under the registered autonomy runtime subject
- AND var-layout governance MUST NOT observe noncanonical hook runtime residue

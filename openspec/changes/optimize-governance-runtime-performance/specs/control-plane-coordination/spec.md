# Delta for control-plane-coordination

---

## ADDED Requirements

### Requirement: Repo-Local Entry Points Avoid Bootstrap Facades

Repo-local executable entrypoints that must run before package imports are available MUST keep their
minimal bootstrap logic local to the entrypoint when introducing a shared helper would create a
public facade over private hook runtime authority.

#### Scenario: extensionless Git hooks bootstrap directly

- GIVEN an extensionless Git hook entrypoint needs repository package import roots before loading
  its hook family
- WHEN the hook starts from `.githooks`
- THEN it MUST derive the repository root from its own file path
- AND it MUST prepend the repository root plus package `src` roots before importing the hook family
- AND it MUST NOT import a public facade whose only purpose is to expose private hook-loading
  behavior

### Requirement: IDE Settings Sync Refreshes Git Metadata After Writes

IDE settings synchronization MUST refresh Git index metadata after it writes tracked settings so
subsequent check-only or policy runs observe current filesystem state.

#### Scenario: apply mode refreshes the Git index after copying settings

- GIVEN IDE settings sync copies tracked template files into the IDE settings directory
- WHEN the copy operation succeeds
- THEN the runtime MUST request a Git index refresh for the checkout
- AND expected refresh exit codes that report ordinary stat drift MUST NOT fail the sync operation

#### Scenario: check mode does not mutate Git metadata

- GIVEN IDE settings sync runs in check-only mode
- WHEN the target directory differs from the tracked template
- THEN the runtime MUST report drift without copying files
- AND it MUST NOT refresh the Git index as a side effect

### Requirement: Hook Runtime State Uses Registered Var Subjects

Repo-local hook runtimes that persist transient cache files or lock files MUST write them under a
registered `var/tools/` runtime subject so hook execution cannot create non-canonical var-layout
residue before policy validation runs.

#### Scenario: hook cache and lock files stay under the autonomy runtime subject

- GIVEN pre-commit or pre-push hook runtime state is materialized locally
- WHEN the hook writes cache, governance-facts, or lock files
- THEN those files MUST live under `var/tools/autonomy/`
- AND the hook runtime MUST NOT recreate `var/tools/autonomous/`

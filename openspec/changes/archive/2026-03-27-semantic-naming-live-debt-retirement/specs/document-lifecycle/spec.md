# Delta for Document Lifecycle

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Historical Naming Debt Must Be Explicit And Non-Precedential

Historical naming debt that cannot yet be renamed MUST be tracked as an explicit exception with an
exact path and rationale, and those exceptions MUST not widen the default naming rule. When such
debt is retired, the rename MUST preserve current-truth identity and compatibility in the same
change.

#### Scenario: frozen historical filename remains in place

- GIVEN a historical file keeps a non-faithful filename for compatibility or audit preservation
- WHEN the repository keeps that path live
- THEN the exact path, allowed tokens or patterns, and reason MUST be registered in
  machine-readable policy
- AND the exception MUST remain limited to that path rather than acting as a general allowlist

#### Scenario: new file tries to reuse a historical exception pattern

- GIVEN the semantic naming policy already records a historical exception
- WHEN a new path introduces the same unstable token or rhetorical shell without its own approved
  exception entry
- THEN the semantic naming gate MUST fail the new path
- AND compatibility MUST be handled through redirects or stable-path contracts instead of copied
  debt

#### Scenario: all live naming debt is retired from the governed surface

- GIVEN every previously exception-backed live governed document has been renamed to a semantically
  faithful canonical path
- WHEN maintainers update registry state, redirects, and active references in the same retirement
  wave
- THEN the semantic naming exception inventory MAY become empty
- AND no dormant waiver rows may remain in machine-readable policy once the live debt is gone

### Requirement: DocOS Registry Sync Uses Canonical Filesystem Source

The `scripts.docs.generate_ssot_views` command MUST treat the filesystem as the default current
truth source for SSOT registry synchronization.

#### Scenario: registry sync runs without an explicit source flag

- GIVEN governed SSOT documents live on the repository filesystem
- WHEN `scripts.docs.generate_ssot_views` runs without `--source`
- THEN it MUST default to `filesystem`
- AND the derived registry artifacts MUST be rebuilt from the current filesystem state

#### Scenario: legacy registry-md mode remains explicit only

- GIVEN a maintainer needs compatibility behavior for older workflows
- WHEN `scripts.docs.generate_ssot_views` is invoked with `--source registry-md`
- THEN the command MAY use registry markdown as an explicit compatibility input
- AND that mode MUST not remain the default current-truth source

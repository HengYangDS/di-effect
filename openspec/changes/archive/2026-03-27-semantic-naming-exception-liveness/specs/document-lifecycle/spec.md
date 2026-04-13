# Delta for Document Lifecycle

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Historical Naming Debt Must Be Explicit And Non-Precedential

Historical naming debt that cannot yet be renamed MUST be tracked as an explicit exception with an
exact path and rationale, and those exceptions MUST not widen the default naming rule.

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

#### Scenario: historical exception no longer matches a live path or active shell

- GIVEN the semantic naming policy records a historical naming exception
- WHEN the referenced path disappears or the current filename or change slug no longer triggers the
  declared forbidden token or shell
- THEN the semantic naming gate MUST fail the stale exception entry
- AND maintainers MUST remove the dead exception instead of keeping a dormant waiver

#### Scenario: historical exception stops matching the full current violation set

- GIVEN the semantic naming policy records tokens or shell patterns for one historical path
- WHEN the current filename or change slug contains a forbidden token or shell that is not declared
  by that exception entry
- THEN the semantic naming gate MUST fail the incomplete exception
- AND the exception declaration MUST be tightened or the path must be renamed before the waiver can
  remain active

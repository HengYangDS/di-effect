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

#### Scenario: retiring a live exception-backed document rename

- GIVEN a live governed document is renamed to retire a historical naming exception
- WHEN the rename wave updates repository current truth
- THEN the document registry MUST preserve the existing Doc ID while updating the canonical path and
  title
- AND a compatibility redirect from the retired path to the new canonical path MUST be published
  for the tracked compatibility window

#### Scenario: retiring an exception closes references and the waiver itself

- GIVEN a historical naming exception path has been renamed to a semantically faithful canonical
  path
- WHEN maintainers regenerate DocOS views and refresh active references
- THEN active docs, scripts, and tests MUST resolve to the new canonical path
- AND the retired exception entry MUST be removed from the machine-readable naming policy in that
  same change

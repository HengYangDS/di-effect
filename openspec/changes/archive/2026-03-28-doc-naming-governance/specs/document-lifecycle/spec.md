# Delta for document-lifecycle

______________________________________________________________________

## ADDED Requirements

### Requirement: Active Decision Collection Paths Use Semantic Canonical Roots

Active ADR and DEC decision collections MUST use canonical `accepted/` directory roots rather than
temporal `current/` roots, and registry synchronization MUST preserve document identity through the
tracked redirect map when that rename happens.

#### Scenario: ADR and DEC active collections retire temporal root naming

- GIVEN the active ADR or DEC decision set previously lived under `docs/<series>/current/`
- WHEN maintainers retire that naming debt
- THEN the canonical collection root MUST become `docs/<series>/accepted/`
- AND active docs, scripts, tests, and control-plane metadata MUST refresh to the new canonical path
- AND compatibility redirects from `<series>/current/` to `<series>/accepted/` MUST be published

#### Scenario: registry sync preserves doc identity through redirect-backed rename

- GIVEN the DocOS registry previously tracked a document at `adr/current/adr-001-example.md`
- AND the redirect inventory maps `adr/current/` to `adr/accepted/`
- WHEN registry sync rebuilds from the filesystem after the canonical rename
- THEN the document at `adr/accepted/adr-001-example.md` MUST reuse the existing `doc_id`
- AND ownership, review, and status metadata MUST carry forward unless explicitly changed

### Requirement: Naming Exceptions Are Renewed Before Expiry

The tracked document naming policy MUST require every exception entry to declare an owner, reason,
and expiry date, and MUST fail policy loading once an exception enters the configured review window
or expires.

#### Scenario: naming exception enters the review window

- GIVEN a tracked doc naming exception with `expires_on` inside `governance.review_window_days` of
  the current UTC date
- WHEN `di_effect_tooling.repo.doc_naming_policy` loads the policy
- THEN policy loading MUST fail with the exception identity and remaining days
- AND maintainers MUST renew or retire the entry before the naming gates can pass

#### Scenario: repo convention entry uses a conventional non-Markdown basename

- GIVEN the shared doc naming policy tracks a repo-root convention file such as `LICENSE`
- WHEN the policy loader normalizes repo convention entries
- THEN it MUST accept a single repo filename without requiring a `.md` suffix
- AND it MUST still reject path-shaped values that attempt to encode a repo-relative path

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Naming Exceptions Track Live Convention Files Only

Documentation naming exception lists MUST only retain live convention filenames, live ordered series
directories, live exempt directories, and live repo-root allowlist entries that still resolve on the
governed docs or repository surface, and repo-wide Markdown casing checks MUST resolve those
allowlists from the same tracked naming policy.

#### Scenario: governed docs convention inventory stays aligned to live files

- GIVEN the doc naming policy lists governed-doc convention filenames such as `README.md` or
  `CHANGELOG.md`
- WHEN the doc naming check refreshes its governed inventory under the tracked docs root
- THEN any configured convention filename missing from that live governed surface MUST be reported
- AND only live convention filenames MAY remain exempt in the governed docs lane

#### Scenario: governed ordered and exempt directory inventories stay aligned to live docs

- GIVEN the doc naming policy lists ordered directory or exempt directory segments
- WHEN the doc naming check scans the governed docs surface
- THEN any configured directory segment that no longer appears in live governed doc paths MUST be
  reported
- AND the default ordered-directory inventory MUST remain empty until a reviewed numbered series
  actually exists

#### Scenario: repo-wide markdown casing honors shared policy allowlists

- GIVEN the repository checks Markdown filename casing outside the governed docs root
- WHEN the casing lane evaluates uppercase convention files or repo-root exception files
- THEN it MUST read those allowlists from the tracked doc naming policy
- AND it MUST accept conventional repo-root basenames such as `LICENSE` without forcing a Markdown
  suffix
- AND script-local hard-coded exception inventories MUST not be the source of truth

#### Scenario: repo-wide allowlist inventory stays aligned to live repo files

- GIVEN the tracked doc naming policy lists repo convention filenames or root-allowed Markdown paths
- WHEN the casing lane refreshes its live repository inventory
- THEN any configured repo filename or root-allowed path missing from the live repo surface MUST be
  reported
- AND only live repo-root allowlist entries MAY remain exempt

#### Scenario: generated DocOS health reporting uses semantic kebab-case output

- GIVEN DocOS generates its tracked health report under `docs/_meta/`
- WHEN the health-report artifact path is resolved
- THEN the generated filename MUST follow semantic kebab-case naming as `health-report.md`
- AND the legacy underscore path MUST not remain the default output target

### Requirement: Historical Naming Debt Must Be Explicit And Non-Precedential

Historical naming debt that cannot yet be renamed MUST be tracked as an explicit exception with an
exact path, accountable owner, rationale, review expiry, and active change binding, and those
exceptions MUST not widen the default naming rule. When such debt is retired, the rename MUST
preserve current-truth identity and compatibility in the same change.

#### Scenario: frozen historical filename remains in place

- GIVEN a historical file keeps a non-faithful filename for compatibility or audit preservation
- WHEN the repository keeps that path live
- THEN the exact path, accountable owner, reason, review expiry, active change slug, and allowed
  tokens or patterns MUST be registered in machine-readable policy
- AND the exception MUST remain limited to that path rather than acting as a general allowlist

#### Scenario: live naming exceptions stay inside the review window guardrail

- GIVEN the semantic naming policy records a historical exception for one live path
- WHEN maintainers load the policy for naming checks
- THEN the exception expiry MUST remain outside the configured review window
- AND an expired or near-expiry exception row MUST fail policy loading until maintainers renew or
  retire that debt explicitly

#### Scenario: live naming exception stays bound to an active retirement change

- GIVEN the semantic naming policy records a historical exception for one live path
- WHEN the naming gate validates that exception inventory
- THEN the row MUST declare `change_slug`
- AND `change_slug` MUST resolve under `openspec/changes/<slug>/`
- AND the gate MUST fail if the retirement change is missing or archived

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
- AND a compatibility redirect from the retired path to the new canonical path MUST be published for
  the tracked compatibility window

#### Scenario: retiring an exception closes references and the waiver itself

- GIVEN a historical naming exception path has been renamed to a semantically faithful canonical
  path
- WHEN maintainers regenerate DocOS views and refresh active references
- THEN active docs, scripts, and tests MUST resolve to the new canonical path
- AND the retired exception entry MUST be removed from the machine-readable naming policy in that
  same change

#### Scenario: all live naming debt is retired from the governed surface

- GIVEN every previously exception-backed live governed document has been renamed to a semantically
  faithful canonical path
- WHEN maintainers update registry state, redirects, and active references in the same retirement
  wave
- THEN the semantic naming exception inventory MAY become empty
- AND no dormant waiver rows may remain in machine-readable policy once the live debt is gone

# Delta for Document Lifecycle

______________________________________________________________________

## ADDED Requirements

### Requirement: Doc Size Exceptions Retire When Documents Are Restructured

The documentation size exception inputs MUST retire stale exemptions once a governed document is
restructured so the original path no longer requires the exception.

#### Scenario: docs-root path exemption becomes stale after a split

- GIVEN `.size_exemptions.txt` lists a governed document path under `docs/`
- AND the document is split into companion docs so the original path falls below the hard size
  threshold
- WHEN the documentation size policy inputs are refreshed
- THEN the stale path exemption MUST be removed
- AND the extracted content MUST remain under canonical `docs/` paths

#### Scenario: filename-based size exemption no longer resolves

- GIVEN the doc size policy lists legacy exempt filenames
- AND some of those filenames no longer resolve to any governed document
- WHEN the tracked policy inputs are updated
- THEN the non-resolving filename exemptions MUST be removed
- AND only filenames that still map to live governed docs MAY remain exempt

### Requirement: Naming Exceptions Track Live Convention Files Only

Documentation naming exception lists MUST only retain convention filenames that still exist on the
governed docs surface.

#### Scenario: legacy convention filename disappears from the governed docs surface

- GIVEN the doc naming policy exception list includes a convention filename such as `REGISTRY.md`
- AND the governed `docs/` surface no longer ships that filename
- WHEN the naming policy and check guidance are refreshed
- THEN the stale naming exception MUST be removed
- AND the remaining exception list MUST stay aligned with live convention files such as `README.md`

# Delta for Document Lifecycle

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Naming Exceptions Track Live Convention Files Only

Documentation naming exception lists MUST only retain convention filenames that still exist on the
governed docs surface, and repo-wide Markdown casing checks MUST resolve their uppercase convention
allowlists from the same tracked naming policy.

#### Scenario: governed docs convention inventory stays aligned to live files

- GIVEN the doc naming policy lists governed-doc convention filenames such as `README.md` or
  `CHANGELOG.md`
- WHEN the doc naming check refreshes its governed inventory under the tracked docs root
- THEN any configured convention filename missing from that live governed surface MUST be reported
- AND only live convention filenames MAY remain exempt in the governed docs lane

#### Scenario: repo-wide markdown casing honors shared policy allowlists

- GIVEN the repository checks Markdown filename casing outside the governed docs root
- WHEN the casing lane evaluates uppercase convention files or repo-root exception files
- THEN it MUST read those allowlists from the tracked doc naming policy
- AND script-local hard-coded exception inventories MUST not be the source of truth

#### Scenario: generated DocOS health reporting uses semantic kebab-case output

- GIVEN DocOS generates its tracked health report under `docs/_meta/`
- WHEN the health-report artifact path is resolved
- THEN the generated filename MUST follow semantic kebab-case naming as `health-report.md`
- AND the legacy underscore path MUST not remain the default output target

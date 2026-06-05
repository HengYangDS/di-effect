# Delta for architecture-modeling

---

## ADDED Requirements

### Requirement: Pyan Inner Scope Compatibility Tracks Supported Analyzer Releases

Architecture graph generation MUST preserve third-party pyan inner-scope context-manager state and
body-visible namespace state when the repo-owned compatibility adapter replaces pyan enter behavior
for supported analyzer releases.

#### Scenario: pyan 2.6 inner namespace state is preserved

- GIVEN hosted CI installs the locked pyan analyzer release
- AND that release stores the active inner namespace during `ExecuteInInnerScope.__enter__`
- WHEN the repo-owned adapter enters a known inner scope and delegates exit handling back to pyan
- THEN the adapter MUST expose the same inner namespace attribute expected by pyan `__exit__`
- AND architecture graph generation MUST complete without skipping the pyan backend

#### Scenario: skipped unknown inner scopes expose a fallback namespace

- GIVEN hosted CI installs a pyan analyzer release that reads the context manager namespace inside
  the `with` body
- AND the repo-owned adapter intentionally skips an unknown inner scope shape
- WHEN pyan continues analyzing the body under the outer namespace
- THEN the adapter MUST expose a fallback namespace and node that exist in the current analyzer
  scope
- AND it MUST NOT delegate skipped scopes back to pyan `__exit__`

# Delta for runtime-boundary-loading

---

## ADDED Requirements

### Requirement: Governed Direct Script Entrypoints Bootstrap Tracked Package Imports

Governed direct script entrypoints MUST bootstrap tracked package imports before package-owned
runtime helpers load from the checkout. Touched entrypoints under `scripts/generate`,
`scripts/maintenance`, and `scripts/run` MUST make that bootstrap succeed even when the operator
uses a plain `python scripts/...` path.

#### Scenario: direct path execution loads tracked package helpers

- GIVEN an operator runs one touched entrypoint through `python scripts/... --help`
- WHEN the interpreter initializes the entrypoint from its script directory
- THEN the entrypoint MUST bootstrap the checkout-local repo and package import paths before tracked
  package helper imports execute
- AND the command MUST succeed without requiring `python -m` execution

#### Scenario: package imports still prefer checkout-local helper modules after bootstrap

- GIVEN the host process may already have a non-checkout `di_effect_tooling` installation loaded
- WHEN a touched entrypoint imports its tracked package-owned runtime helpers after bootstrap
- THEN the checkout-local package paths MUST remain visible to the loaded package namespace
- AND the entrypoint MUST continue delegating behavior to the tracked package owner instead of a
  duplicated script-private implementation

### Requirement: Skill Discovery Ignores Primary Worktree Fallback For Non-Checkout Roots

Skill-discovery input resolution MUST treat nested temp or report directories without a local `.git`
marker as non-checkout roots, even when those directories live under a real checkout.

#### Scenario: nested report root does not inherit sibling worktree artifacts

- GIVEN skill discovery evaluates a nested report or temp directory under a checkout
- AND that nested root does not contain its own `.git` marker
- WHEN input resolution evaluates primary-worktree fallbacks for chronicle or test-report artifacts
- THEN it MUST treat the nested root as a non-checkout root
- AND it MUST NOT resolve sibling worktree reports or coverage files as if they belonged to the
  configured root
- AND it MUST ignore surrounding `DI_EFFECT_TEST_REPORT_DIR` and `DI_EFFECT_COVERAGE_XML` runtime
  env when those env values point outside the non-checkout root

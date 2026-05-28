# Delta for Proof Lane Execution

---

## MODIFIED Requirements

### Requirement: Governance Proof Lanes Preserve Semantics While Reducing Repeated Work

Governance proof lanes MUST preserve the same governed target scope, diagnostics, and failure
behavior as the uncached serial implementation, and MAY use repo-state cache hits, host-scaled
worker selection, shared per-process policy state, and conservative source prefilters to reduce
repeated runtime work.

#### Scenario: Markdown reference-label policy step has cache identity

- GIVEN changed-scope policy materializes the Markdown reference-label validation step
- AND the previous successful cache entry matches the selected Markdown paths, validator module, and
  native Markdown policy file
- WHEN the policy runner evaluates preflight cache hits
- THEN the reference-label step MAY be skipped as a reported cache hit
- AND a change to `.config/tooling/repo/doc_native_markdown.toml` or the reference-label validator
  MUST force the step to execute again
- AND the step MUST keep the same diagnostics and command behavior as
  `di-effect docs check content reference-labels`

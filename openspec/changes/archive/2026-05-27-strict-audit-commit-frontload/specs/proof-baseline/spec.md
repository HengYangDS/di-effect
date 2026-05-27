# Delta for proof-baseline

---

## MODIFIED Requirements

### Requirement: Pre-commit Gate

All committed files MUST pass the pre-commit hook chain before being accepted.

#### Scenario: strict prose changed files run before push

- GIVEN a staged Markdown file under `docs`, `rules`, `examples`, `openspec/changes`, or root
  `README.md`
- WHEN the default or full pre-commit lane runs
- THEN it MUST run the strict Vale rule set through `di-effect repo check quality strict-audits`
- AND it MUST use the configured strict Vale scope and config from the strict audit SSOT
- AND it MUST reject deterministic prose violations before the change reaches pre-push

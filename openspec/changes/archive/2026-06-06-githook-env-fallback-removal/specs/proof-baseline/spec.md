## MODIFIED Requirements

### Requirement: Active Epoch Residue Fails Full-Scope Proof

The residue-boundary proof MUST scan active repository guidance and fail closed when current
surfaces present pre-floor Python, runtime-floor, version-suffixed optional Pydantic support claims, retired typing-backport
guidance, retired typing-backport executable lane markers, retired control-plane session-conflict
alias markers, retired config-extension alias markers, retired JSON config-section compatibility
markers, retired bootstrap config no-op markers, or retired MCP auth-token fallback markers,
including policy environment-key constants and env fallback metadata fields, as active authority,
and it MUST reject retired CI GitLab skip alias markers and retired section-governance default-check
no-op markers, retired workflow runtime no-op provider markers, and retired hook-local env fallback
markers in active source.

#### Scenario: active source cannot preserve retired hook-local env fallbacks

- GIVEN active package, tool, CI, githook, or active document surfaces introduce the retired
  `.githooks/_hook/repo/env.py` surface, `_hook.repo.env` import path, or hook-local env/text
  fallback helper markers
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND hook runtime code MUST use the canonical repo env and stdlib text helper modules directly

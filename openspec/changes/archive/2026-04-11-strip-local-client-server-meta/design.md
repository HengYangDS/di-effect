# Design: Strip Local-Client Server Meta

______________________________________________________________________

## Context

`mcp-configuration-governance` already owns target adaptation for local-client
MCP payloads. The compatibility contract currently preserves
`desktop-commander`, replaces semantic `memory`, and leaves server-level
metadata untouched. Repo-local sanitize helpers already treat `_meta` as
non-portable for local-client payloads, so target adaptation and sanitize paths
can disagree about the final payload shape.

This change is intentionally narrow: it does not alter catalog ownership,
profile composition, or server selection. It only makes the local-client export
shape explicit by removing concrete server `_meta` after target rules apply.

______________________________________________________________________

## Decisions

### 1. Strip `_meta` at target adaptation time

The compatibility boundary belongs in `local-client` target adaptation, not in
consumer-specific post-processing. Removing `_meta` there guarantees every
caller that uses the tracked target rules observes the same server payload
shape.

### 2. Keep repo-local sanitize behavior aligned with target adaptation

The repo-local sanitize flow is a projection of the adapted local-client
payload. It should not carry a stricter or looser `_meta` policy than target
adaptation itself. Tests now assert that both paths remove server-level
metadata consistently.

### 3. Make render validation enforce the final contract

`check_mcp_render_contract` is the proof surface for rendered local-client
payloads. The contract check now treats surviving server `_meta` as drift so
future rule edits cannot silently reintroduce metadata that local-client
consumers should not receive.

______________________________________________________________________

## Alternatives Considered

- Strip `_meta` only in repo-local sanitize helpers:
  rejected because AI, Junie, and direct target-adaptation callers would still
  diverge.
- Leave `_meta` in local-client payloads and tolerate consumer variance:
  rejected because the contract would remain implicit and render validation
  could not prove the final payload shape.

______________________________________________________________________

## Risks And Mitigations

- Risk: a future local-client consumer starts relying on server-level `_meta`.
  Mitigation: the contract is now explicit in OpenSpec and enforced by render
  plus sanitize tests, so any reversal would need an intentional spec update.

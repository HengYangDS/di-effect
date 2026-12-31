# Proposal: Governance Chain End-to-End Acceptance

## Why

DR-0098 through DR-0108 built the governance chain in separate measured pieces: the policy
list and its native-owner projections, the three team provisioners, the Zitadel configuration
and claim mapping, and the gateway service over TLS with multiple workers and an audit store.
Each piece was proved against a probe or a stub; none was accepted as one chain against the
real Zitadel, DolphinDB, OpenMetadata and Kubernetes. The deep retrospective of 2026-12-31
names one end-to-end acceptance on one host as the next step, so that the separate pieces
become one accepted path.

## What Changes

- A Compose stack for Zitadel and its Postgres database under `tools/governance`, with a
  bootstrap directory for the first-instance personal access token.
- A service test under `tests/services/governance` that applies the Zitadel configuration with
  `apply_zitadel_configuration`, serves the claims webhook with the Zitadel signature check,
  obtains a real machine-user access token, runs the gateway service over HTTPS with two
  workers and an audit database, calls `/tables` and `/read`, and reads the audit store rows.
- Service tests under `tests/services/heavy` that apply the three team provisions
  (DolphinDB groups, OpenMetadata teams, Kubernetes namespaces) from one policy list to the
  real systems and re-apply them.
- Record the decision in DR-0109; update the data-platform spec, the governance guide, the
  tools README and CONTRIBUTING.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: the governance chain is accepted end to end on one host.

## Impact

- `tools/governance/docker-compose.zitadel.yml` (new), `tools/governance/README.md` (new).
- `tests/services/governance/` (new), `tests/services/heavy/test_governance_provisions.py` (new),
  `tests/services/conftest.py` (heavy profile for the provisions test, shared helpers).
- `docs/decisions/dr-0109-governance-chain-e2e.md` (new), `docs/decisions/README.md`,
  `docs/guides/data-platform/governance-observability.md`, `tools/README.md`,
  `CONTRIBUTING.md`.
- `openspec/changes/governance-chain-e2e/` (this change).
- Out of scope: a human authorization-code login in the chain (DR-0104 has its own probe), a
  production Zitadel deployment, and running these tests in CI.

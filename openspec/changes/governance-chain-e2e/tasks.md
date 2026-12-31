# Tasks

## 1. Decision record

- [x] 1.1 Write DR-0109 in the record form. Done when it records the chain, its parts and the
      out-of-scope items, and the decisions index lists it.

## 2. Stacks and fixtures

- [x] 2.1 Add `tools/governance/docker-compose.zitadel.yml` and `tools/governance/README.md`.
      Done when the stack starts Zitadel and Postgres on loopback with a bootstrap directory
      and the external port equal to the published port.
- [x] 2.2 Add the Zitadel fixture to the service tests. Done when it starts the stack, waits
      for the PAT file and the management API, and removes the stack and bootstrap directory
      at teardown.

## 3. Chain tests

- [x] 3.1 Add `tests/services/governance/test_governance_chain.py`. Done when the test applies
      the Zitadel configuration, serves the signature-checked claims webhook, obtains a
      machine token, runs the gateway over HTTPS with two workers, checks `/tables`, `/read`
      allow and deny, and reads the audit rows.
- [x] 3.2 Add `tests/services/heavy/test_governance_provisions.py`. Done when one test applies
      the DolphinDB groups and OpenMetadata teams from one policy list and re-applies them, and
      a second test applies the Kubernetes namespaces and re-applies them.

## 4. Documentation

- [x] 4.1 Update the governance guide, the tools README and CONTRIBUTING. Done when each
      names the stacks, the variables and how to run the two tests.

## 5. Checks

- [x] 5.1 Run OpenSpec validation, Ruff, Prettier, the type check and the governance unit
      tests. Done when all pass.

## 6. Review fixes

- [ ] 6.1 Resolve the independent review findings.

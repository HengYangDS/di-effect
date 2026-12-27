# data-platform Delta

## ADDED Requirements

### Requirement: Zitadel Actions v2 payloads map to claim responses

The kit MUST map a Zitadel Actions v2 token-function payload to an `append_claims` response for
the kind, actor and on-behalf-of claim names of the claim contract, taking only user metadata
whose keys equal those names, base64-decoding each value and returning the claims in contract
order.

#### Scenario: Metadata claims fill append claims in contract order

- GIVEN a Zitadel Actions v2 payload whose user metadata holds the kind, actor and on-behalf-of
  claims base64-encoded plus an unrelated key
- WHEN the payload is mapped
- THEN the response MUST carry only those three claims, decoded, in contract order
- Acceptance:
  tests/unit/di_effect_governance/test_zitadel_actions.py::test_metadata_claims_fill_append_claims_in_contract_order

#### Scenario: Invalid payloads are refused

- GIVEN a payload without metadata, a custom contract and invalid payloads (non-mapping payload,
  non-list metadata, an entry without a string key, a non-string, non-base64 or empty value, a
  duplicate key)
- WHEN they are mapped
- THEN a payload without metadata MUST return no claims, a custom contract MUST name the mapped
  keys, and each invalid payload MUST be refused
- Acceptance:
  tests/unit/di_effect_governance/test_zitadel_actions.py::test_a_payload_without_metadata_returns_no_claims,
  tests/unit/di_effect_governance/test_zitadel_actions.py::test_a_custom_contract_names_the_mapped_metadata_keys,
  tests/unit/di_effect_governance/test_zitadel_actions.py::test_invalid_payloads_are_refused

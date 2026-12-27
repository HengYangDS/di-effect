# data-platform Delta

## ADDED Requirements

### Requirement: The gateway edge authenticates bearer tokens against a cached provider key set and serves the read gateway

The kit MUST provide a WSGI gateway edge that authenticates each request's bearer token
with the OIDC token verifier against a cached provider discovery document and JWKS, and serves
the read gateway's visible table listing and read admission. It MUST answer 401 without a
valid bearer token and 403 for a read the gateway denies, reload the key set for an unknown
key id at most once per cooldown, and keep cached keys in use while a reload fails.

#### Scenario: A bearer token lists visible tables and admits a read

- GIVEN a gateway edge whose issuer serves a discovery document and JWKS, a policy list that
  admits the token's principal, and a bearer token signed by a JWKS key
- WHEN the client calls the table listing with a purpose and candidates and then asks to read
  an allowed table
- THEN the listing MUST return only the visible tables and the read MUST return the admitted
  table, read mode, purpose and policy version, with one discovery and JWKS fetch cached across
  both requests
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_edge.py::test_a_bearer_token_lists_visible_tables_and_admits_a_read

#### Scenario: Bad tokens and denied requests are refused by status

- GIVEN missing, non-bearer, malformed, wrongly scoped, expired or unknown-key-signed tokens,
  a read of a table without a rule, a direct bucket read, invalid bodies and unknown paths or
  methods
- WHEN each request reaches the edge
- THEN each MUST get 401 with a bearer challenge, 403, 400, 404 or 405 as its case requires
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_edge.py::test_bad_tokens_and_denied_requests_are_refused_by_status

#### Scenario: A rotated signing key is fetched after the cooldown

- GIVEN a cached key set without the token's key id and a provider that now publishes that key
- WHEN a token signed by the new key arrives before and after the refresh cooldown
- THEN the edge MUST refuse it before the cooldown without a fetch and MUST fetch the key set
  and admit it after the cooldown, caching the new set afterwards
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_edge.py::test_a_rotated_signing_key_is_fetched_after_the_cooldown

#### Scenario: An unreachable provider is reported and cached keys stay usable

- GIVEN an edge with cached keys and a provider that has become unreachable
- WHEN a request arrives after the cache TTL on that edge and a request arrives at a fresh edge
- THEN the cached keys MUST still verify the token and the fresh edge MUST answer 503
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_edge.py::test_an_unreachable_provider_is_reported_and_cached_keys_stay_usable

#### Scenario: Invalid edge configuration is refused

- GIVEN a blank or non-http issuer, a blank audience, or a negative TTL or cooldown
- WHEN the edge is constructed
- THEN construction MUST raise a value error
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_edge.py::test_invalid_edge_configuration_is_refused

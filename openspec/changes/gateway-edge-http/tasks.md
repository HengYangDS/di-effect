# Tasks

## 1. Decision record

- [x] 1.1 Write DR-0092 in the record form. Done when it records the edge endpoints,
      authentication, key cache, rotation cooldown, statuses and boundary, carries decision id
      DR-0092, status accepted, date 2026-12-28, updates DR-0091, and has the five sections.

## 2. Kit edge

- [x] 2.1 Add `UnknownSigningKeyError` to token verification. Done when an unknown token key
      id raises it, a duplicated key id stays a plain `TokenVerificationError`, and the
      existing token verification tests pass.
- [x] 2.2 Add `GatewayEdge`. Done when a bearer token lists visible tables and admits a read,
      bad tokens and denied requests map to 401, 403, 400, 405 and 404, the key set is cached
      and reloaded after the TTL or once per cooldown for an unknown key id, cached keys stay
      usable during a provider outage, and invalid configuration is refused.

## 3. Tests

- [x] 3.1 Add the acceptance tests named in the spec delta. Done when they pass.

## 4. Documentation

- [x] 4.1 Update the governance guide gateway section with the edge, its endpoints, caching,
      rotation and statuses. Done when it points to DR-0092 and keeps the boundary stated.

## 5. Checks

- [x] 5.1 Run OpenSpec validation, Ruff, the type check and the governance, vendor-import and
      optional-extras tests. Done when all pass.

## 6. Review fixes

- [x] 6.1 Close the independent review findings. Done when a failed initial key load waits for
      the cooldown, a missing extra answers 503, an oversized or negative Content-Length is
      refused, an https issuer requires an https `jwks_uri` and redirects are refused, a
      duplicate key id reloads nothing, the DR matches the path/method order, 405 carries
      `Allow`, a trailing-slash issuer is normalized, a truncated provider response is 503
      rather than an unhandled error, a concurrent rotation reuses the reloaded keys, a blank
      repeated purpose is 400, and `UnknownSigningKeyError` has a test.

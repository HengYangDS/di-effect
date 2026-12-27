# Tasks

## 1. Decision record

- [x] 1.1 Write DR-0090 in the record form. Done when it records the measured Zitadel and PyJWT
      facts, the verifier boundary, carries decision id DR-0090, status accepted, date
      2026-12-27, updates DR-0087, and has the five sections.

## 2. Kit model

- [x] 2.1 Add `TokenVerifier` and `TokenVerificationError`. Done when a token signed by a JWKS
      key selects that key by `kid` and verifies algorithm, signature, issuer, audience, expiry
      and required claims, `principal` maps the verified claims with `principal_from_claims`,
      and bad tokens and invalid configurations are refused.
- [x] 2.2 Add the `oidc` extra with its catalog record and governance integration record. Done
      when the governance manifest's `oidc` extra equals the registry requirement, `all` lists
      it, and the catalog records `pyjwt` as import path `jwt`.

## 3. Tests

- [x] 3.1 Add the acceptance tests named in the spec delta. Done when they pass.

## 4. Documentation

- [x] 4.1 Update the governance guide identity section with the verifier and its `oidc` extra.
      Done when it states the checks, the boundary and the measured Zitadel facts.

## 5. Checks

- [x] 5.1 Run OpenSpec validation, Ruff, the type check and the governance, vendor-import and
      optional-extras tests. Done when all pass.

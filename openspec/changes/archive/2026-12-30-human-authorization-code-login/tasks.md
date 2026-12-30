# Tasks

## 1. Decision record

- [x] 1.1 Write DR-0104 in the record form. Done when it records the measured human
      authorization code flow, the shared audience of the ID token and access token, the `jti`
      rule and the out-of-scope items, and DR-0091 carries its updated passage.

## 2. Kit change

- [x] 2.1 Require a non-empty `jti` claim in `TokenVerifier.verify`. Done when a token without
      a `jti`, with a blank `jti` or with a non-string `jti` raises `TokenVerificationError`
      while a token with a `jti` verifies.

## 3. Tests

- [x] 3.1 Add the acceptance test named in the spec delta. Done when it passes and the existing
      token verification tests still pass.

## 4. Documentation

- [x] 4.1 Update the governance guide. Done when it states the human login flow and the `jti`
      rule.

## 5. Checks

- [x] 5.1 Run OpenSpec validation, Ruff, Prettier, the type check and the governance tests.
      Done when all pass.

## 6. Review fixes

- [x] 6.1 Fix the independent review findings: correct the earlier guide paragraph that still
      named `exp`, `iss` and `aud` and the client-id audience, add `jti` to the verifier
      docstrings, and widen the non-string `jti` test match.

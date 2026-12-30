# data-platform Delta

## MODIFIED Requirements

### Requirement: OIDC access tokens verify against the provider JWKS before claim mapping

The kit MUST verify an OpenID Connect JWT access token against the provider JWKS before mapping
its claims: the header algorithm MUST be in the allowed list (default RS256), the signing key
MUST be selected by its key id, the signature, issuer, audience and expiry MUST verify, and the
token MUST carry a non-empty `jti` claim. It MUST refuse a token that fails any check, and MUST
NOT admit a principal whose claims the mapper refuses.

#### Scenario: A verified token maps its claims to one principal

- GIVEN a verifier with an issuer, an audience and JWKS keys, and a token signed by a JWKS key
  with the issuer, audience, expiry and principal claims
- WHEN the token is verified and mapped
- THEN the verified claims MUST be returned and the principal MUST carry the token's kind,
  subject, team and agent fields
- Acceptance:
  tests/unit/di_effect_governance/test_token_verification.py::test_a_token_verifying_against_the_jwks_maps_to_one_principal

#### Scenario: Bad tokens are refused

- GIVEN tokens with a wrong issuer, wrong audience, expired or missing expiry, missing subject,
  tampered signature, alg none, a disallowed algorithm, unknown or missing key id, or malformed
  text
- WHEN each token is verified
- THEN each MUST raise a token verification error
- Acceptance:
  tests/unit/di_effect_governance/test_token_verification.py::test_tokens_with_a_bad_signature_algorithm_issuer_audience_or_expiry_are_refused

#### Scenario: The key is selected by key id from a rotated key set

- GIVEN a JWKS with two keys and a token signed by one of them
- WHEN the token is verified
- THEN the key whose key id matches MUST verify it, and a token whose key id names another
  key MUST be refused
- Acceptance:
  tests/unit/di_effect_governance/test_token_verification.py::test_a_rotated_key_set_selects_the_key_by_kid

#### Scenario: A verified token without a valid principal claim is refused

- GIVEN a validly signed token without the team claim or with an unknown kind claim
- WHEN its claims are mapped
- THEN the mapping MUST refuse it
- Acceptance:
  tests/unit/di_effect_governance/test_token_verification.py::test_a_verified_token_without_a_valid_principal_claim_is_refused

#### Scenario: An ID token without a jti claim is refused

- GIVEN an ID-token-shaped token signed by a JWKS key with the issuer, the audience shared with
  the access token, the principal claims and no `jti`, a token with a blank `jti` and a token
  with a non-string `jti`
- WHEN each token is verified
- THEN each MUST raise a token verification error
- Acceptance:
  tests/unit/di_effect_governance/test_token_verification.py::test_an_id_token_without_a_jti_claim_is_refused

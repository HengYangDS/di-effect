"""Tests for OIDC access-token verification against the provider JWKS."""

# ============================================================================
# Imports
# ============================================================================

import time
from typing import NoReturn

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt.algorithms import RSAAlgorithm

import di_effect_governance.runtime.integrations.dependencies as governance_deps
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_core.optional.dependencies import OptionalDependencyProbe
from di_effect_governance.identity.claims import ClaimContract
from di_effect_governance.identity.principals import Principal
from di_effect_governance.identity.token_verification import TokenVerificationError
from di_effect_governance.identity.token_verification import TokenVerifier
from di_effect_governance.identity.token_verification import UnknownSigningKeyError
from di_effect_governance.runtime.integrations.registry import INTEGRATION_OIDC

# ============================================================================
# Test Data
# ============================================================================

ISSUER = "http://localhost:18080"
AUDIENCE = "di-effect-gateway"
KIND = "urn:di-effect:principal_kind"
TEAM = "urn:zitadel:iam:user:resourceowner:id"
ACTOR = "urn:di-effect:actor"

# ============================================================================
# Private Helpers
# ============================================================================


def _key(kid: str) -> tuple[rsa.RSAPrivateKey, dict[str, object]]:
    """Return one RSA private key and its public JWKS entry."""
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwk: dict[str, object] = dict(RSAAlgorithm.to_jwk(private.public_key(), as_dict=True))
    jwk.update({"kid": kid, "use": "sig", "alg": "RS256"})
    return private, jwk


def _claims(now: int, **overrides: object) -> dict[str, object]:
    """Return one access-token claim set; a None override removes the claim."""
    base: dict[str, object] = {
        "iss": ISSUER,
        "aud": [AUDIENCE],
        "sub": "person-alice",
        "iat": now - 60,
        "nbf": now - 60,
        "exp": now + 3600,
        "jti": "token-1",
        KIND: "person",
        TEAM: "quant",
    }
    base.update(overrides)
    return {name: value for name, value in base.items() if value is not None}


def _token(private: rsa.RSAPrivateKey, kid: str | None, **overrides: object) -> str:
    headers = {"kid": kid} if kid is not None else {}
    return jwt.encode(
        _claims(int(time.time()), **overrides), private, algorithm="RS256", headers=headers
    )


def _verifier(*jwks: dict[str, object], **overrides: object) -> TokenVerifier:
    return TokenVerifier(issuer=ISSUER, audience=AUDIENCE, keys=jwks, **overrides)


# ============================================================================
# Tests
# ============================================================================


def test_a_token_verifying_against_the_jwks_maps_to_one_principal() -> None:
    private, jwk = _key("key-1")
    verifier = _verifier(jwk)

    claims = verifier.verify(_token(private, "key-1"))
    assert claims["sub"] == "person-alice"
    assert claims[TEAM] == "quant"
    assert verifier.principal(_token(private, "key-1")) == Principal(
        kind="person", subject="person-alice", team="quant"
    )

    agent = verifier.principal(
        _token(private, "key-1", sub="agent:research", **{KIND: "agent", ACTOR: "person:alice"})
    )
    assert (agent.kind, agent.subject, agent.actor, agent.team) == (
        "agent",
        "agent:research",
        "person:alice",
        "quant",
    )


def test_tokens_with_a_bad_signature_algorithm_issuer_audience_or_expiry_are_refused() -> None:
    private, jwk = _key("key-1")
    other_private, _ = _key("key-1")
    now = int(time.time())
    verifier = _verifier(jwk)

    expired = _token(private, "key-1", exp=now - 60, iat=now - 7200, nbf=now - 7200)
    refused = {
        "wrong issuer": _token(private, "key-1", iss="http://evil.example"),
        "wrong audience": _token(private, "key-1", aud=["another-client"]),
        "expired": expired,
        "missing expiry": _token(private, "key-1", exp=None),
        "missing subject": _token(private, "key-1", sub=None),
        "empty subject": _token(private, "key-1", sub=""),
        "signature from another key": _token(other_private, "key-1"),
        "alg none": jwt.encode(_claims(now), None, algorithm="none"),
        "disallowed HS256": jwt.encode(
            _claims(now),
            "a-32-byte-secret-for-the-hs256-refusal-case",
            algorithm="HS256",
            headers={"kid": "key-1"},
        ),
        "unknown key id": _token(private, "key-2"),
        "missing key id": _token(private, None),
        "malformed token": "not-a-jwt",
        "empty token": "",
    }
    for token in refused.values():
        with pytest.raises(TokenVerificationError):
            verifier.verify(token)


def test_leeway_accepts_a_recently_expired_token() -> None:
    private, jwk = _key("key-1")
    now = int(time.time())
    token = _token(private, "key-1", exp=now - 5, iat=now - 3600, nbf=now - 3600)

    with pytest.raises(TokenVerificationError):
        _verifier(jwk).verify(token)
    assert _verifier(jwk, leeway=60).verify(token)["sub"] == "person-alice"


def test_an_id_token_without_a_jti_claim_is_refused() -> None:
    private, jwk = _key("key-1")
    verifier = _verifier(jwk)
    id_like = _token(private, "key-1", jti=None, at_hash="hash", amr=["pwd"], azp="login-client")
    with pytest.raises(TokenVerificationError, match="jti"):
        verifier.verify(id_like)
    with pytest.raises(TokenVerificationError, match="jti"):
        verifier.verify(_token(private, "key-1", jti=" "))
    with pytest.raises(TokenVerificationError, match="jti|JWT ID"):
        verifier.verify(_token(private, "key-1", jti=7))


def test_a_rotated_key_set_selects_the_key_by_kid() -> None:
    first_private, first = _key("key-1")
    second_private, second = _key("key-2")
    verifier = _verifier(first, second)

    assert verifier.verify(_token(second_private, "key-2"))["sub"] == "person-alice"
    with pytest.raises(TokenVerificationError):
        verifier.verify(_token(second_private, "key-1"))

    encryption_key = {**first, "use": "enc"}
    with pytest.raises(TokenVerificationError):
        _verifier(encryption_key).verify(_token(first_private, "key-1"))


def test_a_verified_token_without_a_valid_principal_claim_is_refused() -> None:
    private, jwk = _key("key-1")
    verifier = _verifier(jwk)

    no_team = _token(private, "key-1", **{TEAM: None})
    assert verifier.verify(no_team)["sub"] == "person-alice"
    with pytest.raises(TokenVerificationError, match="required"):
        verifier.principal(no_team)
    with pytest.raises(TokenVerificationError, match="must be one of"):
        verifier.principal(_token(private, "key-1", **{KIND: "root"}))

    contract = ClaimContract(subject_claim="preferred_username")
    custom = _token(private, "key-1", sub=None, preferred_username="alice")
    mapped = _verifier(jwk, contract=contract).principal(custom)
    assert (mapped.subject, mapped.team, mapped.kind) == ("alice", "quant", "person")


def test_a_duplicate_signing_key_id_is_refused() -> None:
    private, jwk = _key("key-1")

    with pytest.raises(TokenVerificationError, match="matches 2"):
        _verifier(jwk, dict(jwk)).verify(_token(private, "key-1"))


def test_a_missing_oidc_dependency_is_a_dependency_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _Missing:
        def require(self, _feature: object = "") -> NoReturn:
            raise DependencyError("missing")

    dependencies = dict(governance_deps._GOVERNANCE_DEPENDENCIES)
    probe = dependencies[INTEGRATION_OIDC]
    dependencies[INTEGRATION_OIDC] = OptionalDependencyProbe(
        dependency_id=probe.dependency_id,
        distribution=probe.distribution,
        import_path=probe.import_path,
        optional_dependency=_Missing(),
    )
    monkeypatch.setattr(governance_deps, "_GOVERNANCE_DEPENDENCIES", dependencies)
    private, jwk = _key("key-1")

    with pytest.raises(DependencyError):
        _verifier(jwk).verify(_token(private, "key-1"))


def test_invalid_verifier_configuration_is_refused() -> None:
    _, jwk = _key("key-1")

    with pytest.raises(ValueError, match="issuer"):
        TokenVerifier(issuer=" ", audience=AUDIENCE, keys=(jwk,))
    with pytest.raises(ValueError, match="audience"):
        TokenVerifier(issuer=ISSUER, audience="", keys=(jwk,))
    with pytest.raises(ValueError, match="key"):
        TokenVerifier(issuer=ISSUER, audience=AUDIENCE, keys=())
    with pytest.raises(ValueError, match="kid"):
        TokenVerifier(issuer=ISSUER, audience=AUDIENCE, keys=({"kty": "RSA"},))
    with pytest.raises(ValueError, match="algorithm"):
        TokenVerifier(issuer=ISSUER, audience=AUDIENCE, keys=(jwk,), algorithms=())
    with pytest.raises(ValueError, match="algorithm"):
        TokenVerifier(issuer=ISSUER, audience=AUDIENCE, keys=(jwk,), algorithms=("RS256", "none"))
    with pytest.raises(ValueError, match="algorithm"):
        TokenVerifier(issuer=ISSUER, audience=AUDIENCE, keys=(jwk,), algorithms=("",))


def test_an_unknown_signing_key_id_raises_the_unknown_key_error() -> None:
    private, jwk = _key("key-1")

    with pytest.raises(UnknownSigningKeyError):
        _verifier(jwk).verify(_token(private, "key-2"))

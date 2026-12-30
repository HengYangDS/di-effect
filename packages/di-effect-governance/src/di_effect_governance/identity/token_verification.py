"""OIDC access-token verification at the gateway edge.

Responsibility: verify an OpenID Connect JWT access token against the provider JWKS and map its
verified claims to one principal.
Usage: construct `TokenVerifier` with the discovered issuer, the API audience and the JWKS keys,
then call `principal(token)` or `verify(token)`.
Boundary: algorithm, signature, issuer, audience, expiry and `jti` checks plus principal mapping
only; it fetches no discovery document or key set and makes no authorization decision. Configure
`audience` with the API's project audience, never a login client id: a Zitadel ID token shares
the issuer, the signing keys and, for a human login, the project audience, so the required
`jti` claim is what keeps an ID token from passing as an access token.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence

from attrs import frozen

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_governance.identity.claims import DEFAULT_CLAIM_CONTRACT
from di_effect_governance.identity.claims import ClaimContract
from di_effect_governance.identity.claims import principal_from_claims
from di_effect_governance.identity.principals import Principal
from di_effect_governance.runtime.integrations.dependencies import require_governance_dependency
from di_effect_governance.runtime.integrations.registry import INTEGRATION_OIDC

# ============================================================================
# Types and Constants
# ============================================================================

__all__ = ("TokenVerificationError", "TokenVerifier", "UnknownSigningKeyError")

_REQUIRED_CLAIMS = ("exp", "iss", "aud", "jti")


class TokenVerificationError(ValueError):
    """Raised when a token fails algorithm, signature, issuer, audience, expiry or jti checks."""


class UnknownSigningKeyError(TokenVerificationError):
    """Raised when the token header's key id matches no signing key in the verifier's key set."""


@frozen
class TokenVerifier:
    """Verifies OIDC access tokens against one provider's JWKS and maps their claims."""

    issuer: str
    audience: str
    keys: Sequence[Mapping[str, object]]
    algorithms: Sequence[str] = ("RS256",)
    leeway: float = 0.0
    contract: ClaimContract = DEFAULT_CLAIM_CONTRACT

    def __attrs_post_init__(self) -> None:
        """Refuse a verifier configuration that could not select or check a key."""
        if not isinstance(self.issuer, str) or not self.issuer.strip():
            raise ValueError("issuer must be a non-empty string")
        if not isinstance(self.audience, str) or not self.audience.strip():
            raise ValueError("audience must be a non-empty string")
        if not self.algorithms:
            raise ValueError("at least one algorithm is required")
        for algorithm in self.algorithms:
            if not isinstance(algorithm, str) or not algorithm.strip():
                raise ValueError("every algorithm must be a non-empty string")
            if algorithm.strip().lower() == "none":
                raise ValueError("the none algorithm is refused")
        keys = tuple(self.keys)
        if not keys:
            raise ValueError("at least one JWKS key is required")
        for key in keys:
            kid = key.get("kid") if isinstance(key, Mapping) else None
            if not isinstance(kid, str) or not kid.strip():
                raise ValueError("every JWKS key must carry a non-empty kid")
        object.__setattr__(self, "keys", keys)
        object.__setattr__(self, "algorithms", tuple(self.algorithms))

    def verify(self, token: str) -> dict[str, object]:
        """Check algorithm, signature, issuer, audience, expiry and jti; return the claims."""
        jwt = require_governance_dependency(INTEGRATION_OIDC, feature="token_verifier")
        if not isinstance(token, str) or not token.strip():
            raise TokenVerificationError("token must be a non-empty string")
        try:
            header = jwt.get_unverified_header(token)
        except jwt.PyJWTError as exc:
            raise TokenVerificationError(f"token is not a JWT: {exc}") from exc
        algorithm = header.get("alg")
        if algorithm not in self.algorithms:
            raise TokenVerificationError(
                f"token algorithm {algorithm!r} is not one of {', '.join(self.algorithms)}"
            )
        key = self._signing_key(jwt, header.get("kid"), algorithm)
        try:
            claims = jwt.decode(
                token,
                key,
                algorithms=list(self.algorithms),
                issuer=self.issuer,
                audience=self.audience,
                leeway=self.leeway,
                options={"require": list(_REQUIRED_CLAIMS)},
            )
        except (jwt.PyJWTError, NotImplementedError) as exc:
            raise TokenVerificationError(str(exc)) from exc
        subject = claims.get(self.contract.subject_claim)
        if not isinstance(subject, str) or not subject.strip():
            raise TokenVerificationError(
                f"claim {self.contract.subject_claim!r} must be a non-empty string"
            )
        jti = claims.get("jti")
        if not isinstance(jti, str) or not jti.strip():
            raise TokenVerificationError("claim 'jti' must be a non-empty string")
        return claims

    def principal(self, token: str) -> Principal:
        """Verify the token and map its claims to one principal with its team."""
        claims = self.verify(token)
        try:
            return principal_from_claims(claims, contract=self.contract)
        except ValueError as exc:
            raise TokenVerificationError(str(exc)) from exc

    def _signing_key(self, jwt: DynamicValue, kid: object, algorithm: str) -> object:
        """Return the public key whose kid matches the token header's kid."""
        if not isinstance(kid, str) or not kid.strip():
            raise TokenVerificationError("token header carries no key id")
        matches = [
            key for key in self.keys if key.get("kid") == kid and key.get("use") in (None, "sig")
        ]
        if not matches:
            raise UnknownSigningKeyError(f"token key id {kid!r} matches no signing key")
        if len(matches) > 1:
            raise TokenVerificationError(
                f"token key id {kid!r} matches {len(matches)} signing keys"
            )
        try:
            return jwt.PyJWK.from_dict(dict(matches[0]), algorithm=algorithm).key
        except (jwt.PyJWTError, NotImplementedError) as exc:
            raise TokenVerificationError(f"JWKS key {kid!r} is unusable: {exc}") from exc

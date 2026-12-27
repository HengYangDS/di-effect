"""OIDC claims to principal mapping.

Responsibility: map verified OpenID Connect claims to one principal of the four kinds and its
team.
Usage: import at the gateway edge after the token's signature, issuer, audience and expiry pass.
Boundary: pure mapping only; no token fetch, no signature check and no authorization decision.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from attrs import frozen

from di_effect_governance.identity.principals import PRINCIPAL_KINDS
from di_effect_governance.identity.principals import Principal

# ============================================================================
# Types and Constants
# ============================================================================

__all__ = ("DEFAULT_CLAIM_CONTRACT", "ClaimContract", "principal_from_claims")


@frozen
class ClaimContract:
    """The claim names one identity provider contract supplies to the mapper."""

    subject_claim: str = "sub"
    team_claim: str = "urn:zitadel:iam:user:resourceowner:id"
    kind_claim: str = "urn:di-effect:principal_kind"
    actor_claim: str = "urn:di-effect:actor"
    on_behalf_of_claim: str = "urn:di-effect:on_behalf_of"


DEFAULT_CLAIM_CONTRACT = ClaimContract()

# ============================================================================
# Public API
# ============================================================================


def principal_from_claims(
    claims: Mapping[str, object], *, contract: ClaimContract = DEFAULT_CLAIM_CONTRACT
) -> Principal:
    """Map verified claims to one principal with its team; refuse an incomplete claim set."""
    if not isinstance(claims, Mapping):
        raise TypeError("claims must be a mapping")
    kind = _required_text(claims, contract.kind_claim)
    if kind not in PRINCIPAL_KINDS:
        raise ValueError(
            f"claim {contract.kind_claim!r} must be one of {', '.join(PRINCIPAL_KINDS)} "
            f"(got {kind!r})"
        )
    return Principal(
        kind=kind,
        subject=_required_text(claims, contract.subject_claim),
        team=_required_text(claims, contract.team_claim),
        actor=_optional_text(claims, contract.actor_claim),
        on_behalf_of=_optional_text(claims, contract.on_behalf_of_claim),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _required_text(claims: Mapping[str, object], name: str) -> str:
    """Return one required string claim or refuse a missing or non-string value."""
    if name not in claims or claims[name] is None:
        raise ValueError(f"claim {name!r} is required")
    value = claims[name]
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"claim {name!r} must be a non-empty string")
    return value.strip()


def _optional_text(claims: Mapping[str, object], name: str) -> str | None:
    """Return an optional string claim, refusing a present non-string value."""
    value = claims.get(name)
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"claim {name!r} must be a non-empty string when present")
    return value.strip()

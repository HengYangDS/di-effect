"""Identity principals for the data platform.

Responsibility: model the four principal kinds one OIDC identity serves and their validation.
Usage: import from the policy list compiler, the gateway and audit record builders.
Boundary: value models only; no token exchange, no identity provider client and no grants.
"""

# ============================================================================
# Imports
# ============================================================================

from attrs import field
from attrs import frozen

from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Types and Constants
# ============================================================================

PRINCIPAL_KINDS = ("person", "workload_run", "service_account", "agent")
AUTH_METHOD = "oidc"

# ============================================================================
# Public API
# ============================================================================


@frozen
class Principal:
    """One authenticated principal; an agent carries its subject and actor explicitly."""

    kind: str
    subject: str
    team: str
    actor: str | None = None
    on_behalf_of: str | None = None
    auth_method: str = field(default=AUTH_METHOD)

    def __attrs_post_init__(self) -> None:
        """Validate the principal kind and the agent fields."""
        if self.kind not in PRINCIPAL_KINDS:
            raise ValueError(
                f"principal kind must be one of {', '.join(PRINCIPAL_KINDS)} (got {self.kind!r})"
            )
        object.__setattr__(self, "subject", normalize_non_empty_str(self.subject, field="subject"))
        object.__setattr__(self, "team", normalize_non_empty_str(self.team, field="team"))
        if self.auth_method != AUTH_METHOD:
            raise ValueError(f"principal auth_method must be {AUTH_METHOD!r}")
        if self.kind == "agent":
            if self.actor is None:
                raise ValueError("an agent principal requires an actor")
            object.__setattr__(self, "actor", normalize_non_empty_str(self.actor, field="actor"))
            if self.actor == self.subject:
                raise ValueError("an agent principal's actor must differ from its subject")
            if self.on_behalf_of is not None:
                object.__setattr__(
                    self,
                    "on_behalf_of",
                    normalize_non_empty_str(self.on_behalf_of, field="on_behalf_of"),
                )
            return
        if self.actor is not None:
            raise ValueError("only an agent principal carries an actor")
        if self.on_behalf_of is not None:
            raise ValueError("only an agent principal carries on_behalf_of")
        object.__setattr__(self, "actor", None)
        object.__setattr__(self, "on_behalf_of", None)

    def to_payload(self) -> dict[str, object]:
        """Return a deterministic payload."""
        return {
            "kind": self.kind,
            "subject": self.subject,
            "team": self.team,
            "actor": self.actor,
            "on_behalf_of": self.on_behalf_of,
            "auth_method": self.auth_method,
        }


def agent_principal(
    subject: str, actor: str, *, team: str, on_behalf_of: str | None = None
) -> Principal:
    """Return an agent principal; it names its own subject, team and the actor it acts for."""
    return Principal(
        kind="agent", subject=subject, team=team, actor=actor, on_behalf_of=on_behalf_of
    )

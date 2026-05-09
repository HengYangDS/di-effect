"""Security helpers.

Responsibility: Centralize optional security utilities and guards.
Usage: Use to apply security helpers with optional deps.
Boundary: No identity provider integration.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import cast

from di_effect_core.constants import DEFAULT_ENCODING
from di_effect_core.optional.core import require_optional
from di_effect_security.dependencies import security_optional_dependency
from di_effect_security.registry import DEPENDENCY_BCRYPT
from di_effect_security.registry import DEPENDENCY_CRYPTOGRAPHY
from di_effect_security.registry import DEPENDENCY_PYJWT

# ============================================================================
# Types and Constants
# ============================================================================

_BCRYPT = security_optional_dependency(DEPENDENCY_BCRYPT)
_JWT = security_optional_dependency(DEPENDENCY_PYJWT)
_CRYPTOGRAPHY = security_optional_dependency(DEPENDENCY_CRYPTOGRAPHY)

# ============================================================================
# Public API
# ============================================================================


def hash_password(password: bytes, *, rounds: int = 12) -> bytes:
    """Hash a password with bcrypt (requires bcrypt)."""
    bcrypt = require_optional(_BCRYPT, feature='hash_password', label=DEPENDENCY_BCRYPT)
    salt = bcrypt.gensalt(rounds)
    return cast(bytes, bcrypt.hashpw(password, salt))


def verify_password(password: bytes, hashed: bytes) -> bool:
    """Verify a password hash with bcrypt (requires bcrypt)."""
    bcrypt = require_optional(_BCRYPT, feature='verify_password', label=DEPENDENCY_BCRYPT)
    return bool(bcrypt.checkpw(password, hashed))


def encode_jwt(payload: Mapping[str, object], secret: str, algorithm: str = 'HS256') -> str:
    """Encode a JWT (requires pyjwt)."""
    jwt = require_optional(_JWT, feature='encode_jwt', label=DEPENDENCY_PYJWT)
    token = jwt.encode(payload, secret, algorithm=algorithm)
    if isinstance(token, bytes):
        return token.decode(DEFAULT_ENCODING)
    return cast(str, token)


def decode_jwt(
    token: str, secret: str, algorithms: Optional[Iterable[str]] = None
) -> Mapping[str, object]:
    """Decode a JWT (requires pyjwt)."""
    jwt = require_optional(_JWT, feature='decode_jwt', label=DEPENDENCY_PYJWT)
    algo_list = list(algorithms) if algorithms else ['HS256']
    return cast(Mapping[str, object], jwt.decode(token, secret, algorithms=algo_list))


def require_cryptography(feature: str = 'crypto') -> object:
    """Return cryptography module or raise when missing."""
    return require_optional(
        _CRYPTOGRAPHY,
        feature=feature,
        label=DEPENDENCY_CRYPTOGRAPHY,
    )

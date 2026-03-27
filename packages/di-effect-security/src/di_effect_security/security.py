"""Security helpers.

Responsibility: Centralize optional security utilities and guards.
Usage: Use to apply security helpers with optional deps.
Boundary: No identity provider integration.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import cast

from di_effect_core.constants import DEFAULT_ENCODING
from di_effect_core.optional.core import optional

# ============================================================================
# Dependency Guard
# ============================================================================

_BCRYPT = optional('bcrypt')
_JWT = optional('pyjwt', import_path='jwt')
_CRYPTOGRAPHY = optional('cryptography')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'hash_password',
    'verify_password',
    'encode_jwt',
    'decode_jwt',
    'require_cryptography',
]

# ============================================================================
# Public API
# ============================================================================


def hash_password(password: bytes, *, rounds: int = 12) -> bytes:
    """Hash a password with bcrypt (requires bcrypt).

    Args:
        password (bytes): Input password.
        rounds (int): Input rounds.

    Returns:
        bytes: Computed result.
    """
    bcrypt = _BCRYPT.require('hash_password')
    salt = bcrypt.gensalt(rounds)
    return cast(bytes, bcrypt.hashpw(password, salt))


def verify_password(password: bytes, hashed: bytes) -> bool:
    """Verify a password hash with bcrypt (requires bcrypt).

    Args:
        password (bytes): Input password.
        hashed (bytes): Input hashed.

    Returns:
        bool: Computed result.
    """
    bcrypt = _BCRYPT.require('verify_password')
    return bool(bcrypt.checkpw(password, hashed))


def encode_jwt(payload: Mapping[str, Any], secret: str, algorithm: str = 'HS256') -> str:
    """Encode a JWT (requires pyjwt).

    Args:
        payload (Mapping[str, Any]): Input payload.
        secret (str): Input secret.
        algorithm (str): Input algorithm.

    Returns:
        str: Computed result.
    """
    jwt = _JWT.require('encode_jwt')
    token = jwt.encode(payload, secret, algorithm=algorithm)
    if isinstance(token, bytes):
        return token.decode(DEFAULT_ENCODING)
    return cast(str, token)


def decode_jwt(
    token: str, secret: str, algorithms: Optional[Iterable[str]] = None
) -> Mapping[str, Any]:
    """Decode a JWT (requires pyjwt).

    Args:
        token (str): Input token.
        secret (str): Input secret.
        algorithms (Optional[Iterable[str]]): Input algorithms.

    Returns:
        Mapping[str, Any]: Computed result.
    """
    jwt = _JWT.require('decode_jwt')
    algo_list = list(algorithms) if algorithms else ['HS256']
    return cast(Mapping[str, Any], jwt.decode(token, secret, algorithms=algo_list))


def require_cryptography(feature: str = 'crypto') -> Any:
    """Return cryptography module or raise when missing.

    Args:
        feature (str): Input feature.

    Returns:
        Any: Computed result.
    """
    return _CRYPTOGRAPHY.require(feature)

"""Shared TypeVar and type alias definitions.

Responsibility: Define centralized TypeVars and aliases for SSOT.
Usage: Import shared types instead of redeclaring.
Boundary: No runtime logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TypeVar

from di_effect_core.keys.core import DepKey
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.core import TypeKey

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'R',
    'E',
    'T',
    'K',
    'KType',
    'KName',
    'E_contra',
    'T_contra',
]

# ============================================================================
# Types and Constants
# ============================================================================

R = TypeVar('R')
E = TypeVar('E', bound=Exception)
T = TypeVar('T')

K = TypeVar('K', bound=DepKey)

# ============================================================================
# Public API
# ============================================================================

KType = TypeVar('KType', bound=TypeKey)
KName = TypeVar('KName', bound=NameKey)

# Contravariant types for consumer callbacks
E_contra = TypeVar('E_contra', bound=Exception, contravariant=True)
T_contra = TypeVar('T_contra', contravariant=True)

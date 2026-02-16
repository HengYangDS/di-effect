"""Centralized TypeVar definitions (SSOT)."""

# ============================================================================
# Imports
# ============================================================================

from typing import TypeVar

from di_effect_core.keys import DepKey
from di_effect_core.keys import NameKey
from di_effect_core.keys import TypeKey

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

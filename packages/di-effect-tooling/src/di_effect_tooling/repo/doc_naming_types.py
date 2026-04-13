"""Types and constants for document naming policy.

Responsibility: define common naming patterns and exceptions.
Usage: import from doc_naming_policy or other policy-aware tools.
Boundary: static metadata and exception types only.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from pathlib import Path
from typing import NamedTuple

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DOC_NAMING_POLICY_DEFAULT_PATH',
    'DOC_NAMING_POLICY_ENV',
    'DOC_NAMING_POLICY_PATH',
    'DocNamingError',
    'DocNamingExceptionEntry',
    'DocNamingPolicyViolation',
]

# ============================================================================
# Types and Constants
# ============================================================================

DOC_NAMING_POLICY_ENV = 'DI_EFFECT_DOC_NAMING_POLICY_PATH'
DOC_NAMING_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/doc_naming.toml')
DOC_NAMING_POLICY_PATH = DOC_NAMING_POLICY_DEFAULT_PATH.as_posix()


class DocNamingError(Exception):
    """Base exception for document naming policy errors."""


class DocNamingPolicyViolation(NamedTuple):
    """Payload for one document naming policy violation.

    Attributes:
        path (str): The relative path to the non-compliant document.
        reason (str): The human-readable reason for the violation.
        rule (str): The rule identifier that was violated.
    """

    path: str
    reason: str
    rule: str


class DocNamingExceptionEntry(NamedTuple):
    """One structured doc naming exception entry.

    Attributes:
        value (str): Exception value for the target category.
        owner (str): Owner accountable for the exception.
        reason (str): Human-readable reason for the exception.
        expires_on (date): Review expiry date for the exception.
    """

    value: str
    owner: str
    reason: str
    expires_on: date

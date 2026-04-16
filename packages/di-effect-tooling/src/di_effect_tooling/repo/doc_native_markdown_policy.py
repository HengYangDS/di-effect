"""Doc native markdown policy helpers.

Responsibility: Load forbidden MyST/Sphinx pattern rules from policy TOML.
Usage: Import constants in native markdown checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Pattern

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DOC_NATIVE_MARKDOWN_FENCE_RE',
    'DOC_NATIVE_MARKDOWN_MYST_DIRECTIVE_RE',
    'DOC_NATIVE_MARKDOWN_MYST_FENCE_RE',
    'DOC_NATIVE_MARKDOWN_MYST_ROLE_RE',
    'DOC_NATIVE_MARKDOWN_POLICY_DEFAULT_PATH',
    'DOC_NATIVE_MARKDOWN_POLICY_ENV',
    'DOC_NATIVE_MARKDOWN_POLICY_PATH',
    'DOC_NATIVE_MARKDOWN_ROLE_RE',
    'DOC_NATIVE_MARKDOWN_RST_DIRECTIVE_RE',
]

# ============================================================================
# Types and Constants
# ============================================================================

DOC_NATIVE_MARKDOWN_POLICY_ENV = 'DI_EFFECT_DOC_NATIVE_MARKDOWN_POLICY_PATH'
DOC_NATIVE_MARKDOWN_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/doc_native_markdown.toml')
DOC_NATIVE_MARKDOWN_POLICY_PATH = DOC_NATIVE_MARKDOWN_POLICY_DEFAULT_PATH.as_posix()

DOC_NATIVE_MARKDOWN_FENCE_RE = None  # type: object
DOC_NATIVE_MARKDOWN_MYST_FENCE_RE = None  # type: object
DOC_NATIVE_MARKDOWN_RST_DIRECTIVE_RE = None  # type: object
DOC_NATIVE_MARKDOWN_MYST_DIRECTIVE_RE = None  # type: object
DOC_NATIVE_MARKDOWN_ROLE_RE = None  # type: object
DOC_NATIVE_MARKDOWN_MYST_ROLE_RE = None  # type: object

# ============================================================================
# Private Helpers
# ============================================================================


def _compile_pattern(raw: object) -> Pattern[str]:
    if not isinstance(raw, str):
        raise TypeError(f'Expected regex pattern str, got {type(raw).__name__}')
    pattern = raw.strip()
    if not pattern:
        raise ValueError('Regex pattern must be non-empty')
    return re.compile(pattern)


def _apply_payload(payload: dict) -> None:
    global DOC_NATIVE_MARKDOWN_FENCE_RE  # noqa: PLW0603
    global DOC_NATIVE_MARKDOWN_MYST_FENCE_RE  # noqa: PLW0603
    global DOC_NATIVE_MARKDOWN_RST_DIRECTIVE_RE  # noqa: PLW0603
    global DOC_NATIVE_MARKDOWN_MYST_DIRECTIVE_RE  # noqa: PLW0603
    global DOC_NATIVE_MARKDOWN_ROLE_RE  # noqa: PLW0603
    global DOC_NATIVE_MARKDOWN_MYST_ROLE_RE  # noqa: PLW0603

    patterns = payload['patterns']
    DOC_NATIVE_MARKDOWN_FENCE_RE = _compile_pattern(patterns['fence'])
    DOC_NATIVE_MARKDOWN_MYST_FENCE_RE = _compile_pattern(patterns['myst_fence'])
    DOC_NATIVE_MARKDOWN_RST_DIRECTIVE_RE = _compile_pattern(patterns['rst_directive'])
    DOC_NATIVE_MARKDOWN_MYST_DIRECTIVE_RE = _compile_pattern(patterns['myst_directive'])
    DOC_NATIVE_MARKDOWN_ROLE_RE = _compile_pattern(patterns['role'])
    DOC_NATIVE_MARKDOWN_MYST_ROLE_RE = _compile_pattern(patterns['myst_role'])


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=DOC_NATIVE_MARKDOWN_POLICY_ENV,
    default_rel=DOC_NATIVE_MARKDOWN_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)

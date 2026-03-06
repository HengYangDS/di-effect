"""Doc native markdown policy helpers.

Responsibility: Load forbidden MyST/Sphinx pattern rules from policy TOML.
Usage: Import constants in native markdown checks.
Boundary: Parse policy file with safe fallbacks.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Pattern

from di_effect_tooling.repo.policy_loader import load_toml_policy_default
from di_effect_tooling.repo.policy_loader import load_toml_policy_override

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

_DEFAULT_FENCE_PATTERN = ''
_DEFAULT_MYST_FENCE_PATTERN = ''
_DEFAULT_RST_DIRECTIVE_PATTERN = ''
_DEFAULT_MYST_DIRECTIVE_PATTERN = ''
_DEFAULT_ROLE_PATTERN = ''
_DEFAULT_MYST_ROLE_PATTERN = ''

# ============================================================================
# Private Helpers
# ============================================================================


def _compile_pattern(raw: object, *, fallback: str) -> Pattern[str]:
    """Compile regex pattern with fallback.

    Args:
        raw (object): Candidate regex value.
        fallback (str): Fallback regex value.

    Returns:
        Pattern[str]: Compiled regex.
    """
    pattern = fallback
    if isinstance(raw, str) and raw.strip():
        pattern = raw.strip()
    try:
        return re.compile(pattern)
    except re.error:
        return re.compile(fallback)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global DOC_NATIVE_MARKDOWN_FENCE_RE  # noqa: PLW0603
    global DOC_NATIVE_MARKDOWN_MYST_FENCE_RE  # noqa: PLW0603
    global DOC_NATIVE_MARKDOWN_RST_DIRECTIVE_RE  # noqa: PLW0603
    global DOC_NATIVE_MARKDOWN_MYST_DIRECTIVE_RE  # noqa: PLW0603
    global DOC_NATIVE_MARKDOWN_ROLE_RE  # noqa: PLW0603
    global DOC_NATIVE_MARKDOWN_MYST_ROLE_RE  # noqa: PLW0603

    patterns = payload.get('patterns')
    if not isinstance(patterns, dict):
        return
    DOC_NATIVE_MARKDOWN_FENCE_RE = _compile_pattern(
        patterns.get('fence'),
        fallback=_DEFAULT_FENCE_PATTERN,
    )
    DOC_NATIVE_MARKDOWN_MYST_FENCE_RE = _compile_pattern(
        patterns.get('myst_fence'),
        fallback=_DEFAULT_MYST_FENCE_PATTERN,
    )
    DOC_NATIVE_MARKDOWN_RST_DIRECTIVE_RE = _compile_pattern(
        patterns.get('rst_directive'),
        fallback=_DEFAULT_RST_DIRECTIVE_PATTERN,
    )
    DOC_NATIVE_MARKDOWN_MYST_DIRECTIVE_RE = _compile_pattern(
        patterns.get('myst_directive'),
        fallback=_DEFAULT_MYST_DIRECTIVE_PATTERN,
    )
    DOC_NATIVE_MARKDOWN_ROLE_RE = _compile_pattern(
        patterns.get('role'),
        fallback=_DEFAULT_ROLE_PATTERN,
    )
    DOC_NATIVE_MARKDOWN_MYST_ROLE_RE = _compile_pattern(
        patterns.get('myst_role'),
        fallback=_DEFAULT_MYST_ROLE_PATTERN,
    )


# ============================================================================
# Module State
# ============================================================================

DOC_NATIVE_MARKDOWN_FENCE_RE = re.compile(_DEFAULT_FENCE_PATTERN)
DOC_NATIVE_MARKDOWN_MYST_FENCE_RE = re.compile(_DEFAULT_MYST_FENCE_PATTERN)
DOC_NATIVE_MARKDOWN_RST_DIRECTIVE_RE = re.compile(_DEFAULT_RST_DIRECTIVE_PATTERN)
DOC_NATIVE_MARKDOWN_MYST_DIRECTIVE_RE = re.compile(_DEFAULT_MYST_DIRECTIVE_PATTERN)
DOC_NATIVE_MARKDOWN_ROLE_RE = re.compile(_DEFAULT_ROLE_PATTERN)
DOC_NATIVE_MARKDOWN_MYST_ROLE_RE = re.compile(_DEFAULT_MYST_ROLE_PATTERN)

_DEFAULT_POLICY_PAYLOAD = load_toml_policy_default(
    default_rel=DOC_NATIVE_MARKDOWN_POLICY_DEFAULT_PATH,
)
if _DEFAULT_POLICY_PAYLOAD is not None:
    _apply_payload(_DEFAULT_POLICY_PAYLOAD)

_DEFAULT_FENCE_PATTERN = DOC_NATIVE_MARKDOWN_FENCE_RE
_DEFAULT_MYST_FENCE_PATTERN = DOC_NATIVE_MARKDOWN_MYST_FENCE_RE
_DEFAULT_RST_DIRECTIVE_PATTERN = DOC_NATIVE_MARKDOWN_RST_DIRECTIVE_RE
_DEFAULT_MYST_DIRECTIVE_PATTERN = DOC_NATIVE_MARKDOWN_MYST_DIRECTIVE_RE
_DEFAULT_ROLE_PATTERN = DOC_NATIVE_MARKDOWN_ROLE_RE
_DEFAULT_MYST_ROLE_PATTERN = DOC_NATIVE_MARKDOWN_MYST_ROLE_RE

_OVERRIDE_POLICY_PAYLOAD = load_toml_policy_override(
    env_key=DOC_NATIVE_MARKDOWN_POLICY_ENV,
)
if _OVERRIDE_POLICY_PAYLOAD is not None:
    _apply_payload(_OVERRIDE_POLICY_PAYLOAD)

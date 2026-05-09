"""Doc native markdown policy helpers.

Responsibility: Load forbidden MyST/Sphinx pattern rules from policy TOML.
Usage: Import constants in native markdown checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_pattern_fields
from di_effect_tooling.repo.runtime.policy.loading import load_toml_policy_strict

# ============================================================================
# Types and Constants
# ============================================================================

DOC_NATIVE_MARKDOWN_POLICY_ENV = 'DI_EFFECT_DOC_NATIVE_MARKDOWN_POLICY_PATH'
DOC_NATIVE_MARKDOWN_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/doc_native_markdown.toml')
DOC_NATIVE_MARKDOWN_POLICY_PATH = DOC_NATIVE_MARKDOWN_POLICY_DEFAULT_PATH.as_posix()
DOC_NATIVE_MARKDOWN_FENCE_RE: object
DOC_NATIVE_MARKDOWN_MYST_FENCE_RE: object
DOC_NATIVE_MARKDOWN_RST_DIRECTIVE_RE: object
DOC_NATIVE_MARKDOWN_MYST_DIRECTIVE_RE: object
DOC_NATIVE_MARKDOWN_ROLE_RE: object
DOC_NATIVE_MARKDOWN_MYST_ROLE_RE: object
_PATTERN_BINDINGS = (
    ('DOC_NATIVE_MARKDOWN_FENCE_RE', 'fence', 0),
    ('DOC_NATIVE_MARKDOWN_MYST_FENCE_RE', 'myst_fence', 0),
    ('DOC_NATIVE_MARKDOWN_RST_DIRECTIVE_RE', 'rst_directive', 0),
    ('DOC_NATIVE_MARKDOWN_MYST_DIRECTIVE_RE', 'myst_directive', 0),
    ('DOC_NATIVE_MARKDOWN_ROLE_RE', 'role', 0),
    ('DOC_NATIVE_MARKDOWN_MYST_ROLE_RE', 'myst_role', 0),
)

# ============================================================================
# Private Helpers
# ============================================================================


def _apply_payload(payload: dict) -> None:
    bind_pattern_fields(
        globals(),
        payload['patterns'],
        section='patterns',
        bindings=_PATTERN_BINDINGS,
    )


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=DOC_NATIVE_MARKDOWN_POLICY_ENV,
    default_rel=DOC_NATIVE_MARKDOWN_POLICY_DEFAULT_PATH,
)
_POLICY_APPLY_RESULT = _apply_payload(_POLICY_PAYLOAD)

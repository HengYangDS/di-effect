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
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes

# ============================================================================
# Types and Constants
# ============================================================================

DOC_NATIVE_MARKDOWN_POLICY_ENV = 'DI_EFFECT_DOC_NATIVE_MARKDOWN_POLICY_PATH'
DOC_NATIVE_MARKDOWN_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/doc_native_markdown.toml')
DOC_NATIVE_MARKDOWN_POLICY_PATH = DOC_NATIVE_MARKDOWN_POLICY_DEFAULT_PATH.as_posix()
_PATTERN_BINDINGS = (
    ('DOC_NATIVE_MARKDOWN_FENCE_RE', 'fence', 0),
    ('DOC_NATIVE_MARKDOWN_MYST_FENCE_RE', 'myst_fence', 0),
    ('DOC_NATIVE_MARKDOWN_RST_DIRECTIVE_RE', 'rst_directive', 0),
    ('DOC_NATIVE_MARKDOWN_MYST_DIRECTIVE_RE', 'myst_directive', 0),
    ('DOC_NATIVE_MARKDOWN_ROLE_RE', 'role', 0),
    ('DOC_NATIVE_MARKDOWN_MYST_ROLE_RE', 'myst_role', 0),
)

_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'DOC_NATIVE_MARKDOWN_FENCE_RE',
    'DOC_NATIVE_MARKDOWN_MYST_FENCE_RE',
    'DOC_NATIVE_MARKDOWN_RST_DIRECTIVE_RE',
    'DOC_NATIVE_MARKDOWN_MYST_DIRECTIVE_RE',
    'DOC_NATIVE_MARKDOWN_ROLE_RE',
    'DOC_NATIVE_MARKDOWN_MYST_ROLE_RE',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _apply_payload(namespace: dict, payload: dict) -> None:
    bind_pattern_fields(
        namespace,
        payload['patterns'],
        section='patterns',
        bindings=_PATTERN_BINDINGS,
    )


# ============================================================================
# Module State
# ============================================================================

_BOUND_POLICY_VALUES = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=DOC_NATIVE_MARKDOWN_POLICY_ENV,
    default_rel=DOC_NATIVE_MARKDOWN_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)

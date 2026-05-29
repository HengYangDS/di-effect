"""Doc native markdown policy helpers.

Responsibility: Load forbidden MyST/Sphinx pattern rules from policy TOML.
Usage: Import constants in native markdown checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.runtime.markdown.reference_labels as reference_labels
from di_effect_tooling.repo.runtime.markdown.reference_labels import (
    DOC_NATIVE_MARKDOWN_POLICY_DEFAULT_PATH,
)
from di_effect_tooling.repo.runtime.markdown.reference_labels import DOC_NATIVE_MARKDOWN_POLICY_ENV
from di_effect_tooling.repo.runtime.markdown.reference_labels import ReferenceLabelPolicy
from di_effect_tooling.repo.runtime.markdown.reference_labels import bind_reference_label_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_pattern_fields
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes

# ============================================================================
# Types and Constants
# ============================================================================

_PATTERN_BINDINGS = (
    ('DOC_NATIVE_MARKDOWN_FENCE_RE', 'fence', 0),
    ('DOC_NATIVE_MARKDOWN_MYST_FENCE_RE', 'myst_fence', 0),
    ('DOC_NATIVE_MARKDOWN_RST_DIRECTIVE_RE', 'rst_directive', 0),
    ('DOC_NATIVE_MARKDOWN_MYST_DIRECTIVE_RE', 'myst_directive', 0),
    ('DOC_NATIVE_MARKDOWN_ROLE_RE', 'role', 0),
    ('DOC_NATIVE_MARKDOWN_MYST_ROLE_RE', 'myst_role', 0),
)
DOC_NATIVE_MARKDOWN_POLICY_PATH = DOC_NATIVE_MARKDOWN_POLICY_DEFAULT_PATH.as_posix()
_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'DOC_NATIVE_MARKDOWN_FENCE_RE',
    'DOC_NATIVE_MARKDOWN_MYST_FENCE_RE',
    'DOC_NATIVE_MARKDOWN_RST_DIRECTIVE_RE',
    'DOC_NATIVE_MARKDOWN_MYST_DIRECTIVE_RE',
    'DOC_NATIVE_MARKDOWN_ROLE_RE',
    'DOC_NATIVE_MARKDOWN_MYST_ROLE_RE',
    'DOC_NATIVE_MARKDOWN_REFERENCE_GENERIC_LABELS',
    'DOC_NATIVE_MARKDOWN_REFERENCE_SUGGESTED_ROLE_LABELS',
    'DOC_NATIVE_MARKDOWN_REFERENCE_ARCHIVE_PATH_SEGMENTS',
    'DOC_NATIVE_MARKDOWN_REFERENCE_GENERIC_DEFINITION_LABEL_PATTERNS',
    'DOC_NATIVE_MARKDOWN_REFERENCE_SEMANTIC_DEFINITION_LABEL_PATH_GLOBS',
    'DOC_NATIVE_MARKDOWN_REFERENCE_SEMANTIC_DEFINITION_LABEL_PREFIXES',
)

# ============================================================================
# Public API
# ============================================================================


def load_reference_label_policy(root: Path | None = None) -> ReferenceLabelPolicy:
    """Load semantic reference-label policy from the native Markdown policy file."""
    return reference_labels.load_reference_label_policy(root)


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
    bind_reference_label_fields(namespace, payload)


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

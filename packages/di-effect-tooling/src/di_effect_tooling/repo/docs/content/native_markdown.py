"""Doc native markdown policy helpers.

Responsibility: Load forbidden MyST/Sphinx pattern rules from policy TOML.
Usage: Import constants in native markdown checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import cast

from attrs import frozen

from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_pattern_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_string_tuple_fields
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes
from di_effect_tooling.repo.runtime.policy.loading import load_parsed_toml_policy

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
_REFERENCE_LABEL_GENERIC_BINDINGS = (
    ('DOC_NATIVE_MARKDOWN_REFERENCE_GENERIC_LABELS', 'generic_labels'),
)
_REFERENCE_LABEL_ROLE_BINDINGS = (
    ('DOC_NATIVE_MARKDOWN_REFERENCE_SUGGESTED_ROLE_LABELS', 'suggested_role_labels'),
)
_REFERENCE_LABEL_ARCHIVE_BINDINGS = (
    ('DOC_NATIVE_MARKDOWN_REFERENCE_ARCHIVE_PATH_SEGMENTS', 'archive_path_segments'),
)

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
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class ReferenceLabelPolicy:
    """Semantic reference-label policy loaded from the native Markdown policy."""

    generic_labels: frozenset[str]
    suggested_role_labels: tuple[str, ...]
    archive_path_segments: frozenset[str]


def load_reference_label_policy(root: Path | None = None) -> ReferenceLabelPolicy:
    """Load semantic reference-label policy from the native Markdown policy file."""
    return load_parsed_toml_policy(
        root=root,
        env_key=DOC_NATIVE_MARKDOWN_POLICY_ENV,
        default_rel=DOC_NATIVE_MARKDOWN_POLICY_DEFAULT_PATH,
        parse_policy=_parse_reference_label_policy,
        error_label='doc native markdown policy',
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
    _bind_reference_label_fields(namespace, payload)


def _parse_reference_label_policy(payload: dict) -> ReferenceLabelPolicy:
    values: dict[str, object] = {}
    _bind_reference_label_fields(values, payload)
    generic_labels = cast(tuple[str, ...], values['DOC_NATIVE_MARKDOWN_REFERENCE_GENERIC_LABELS'])
    suggested_role_labels = cast(
        tuple[str, ...],
        values['DOC_NATIVE_MARKDOWN_REFERENCE_SUGGESTED_ROLE_LABELS'],
    )
    archive_path_segments = cast(
        tuple[str, ...],
        values['DOC_NATIVE_MARKDOWN_REFERENCE_ARCHIVE_PATH_SEGMENTS'],
    )
    return ReferenceLabelPolicy(
        generic_labels=frozenset(generic_labels),
        suggested_role_labels=suggested_role_labels,
        archive_path_segments=frozenset(archive_path_segments),
    )


def _bind_reference_label_fields(namespace: dict[str, object], payload: dict) -> None:
    table = payload['reference_labels']
    bind_string_tuple_fields(
        namespace,
        table,
        section='reference_labels',
        bindings=_REFERENCE_LABEL_GENERIC_BINDINGS,
        lower=True,
        dedupe=True,
    )
    bind_string_tuple_fields(
        namespace,
        table,
        section='reference_labels',
        bindings=_REFERENCE_LABEL_ROLE_BINDINGS,
        lower=True,
        dedupe=True,
    )
    bind_string_tuple_fields(
        namespace,
        table,
        section='reference_labels',
        bindings=_REFERENCE_LABEL_ARCHIVE_BINDINGS,
        lower=True,
        dedupe=True,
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

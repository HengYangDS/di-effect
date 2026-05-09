"""Documentation naming policy defaults loading.

Responsibility: load naming patterns and structured exception registries from policy TOML.
Usage: import DEFAULTS from documentation governance checks and policy step builders.
Boundary: policy payload binding only; scalar normalization and exception validation live in siblings.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping as MappingABC
from pathlib import Path
from typing import Dict
from typing import Tuple
from typing import cast

from di_effect_tooling.repo.docs.governance.naming.exceptions import bind_exception_fields
from di_effect_tooling.repo.docs.governance.naming.normalization import as_pattern
from di_effect_tooling.repo.docs.governance.naming.normalization import normalize_rel_dir_path
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_int_fields
from di_effect_tooling.repo.runtime.policy.loading import load_toml_policy_strict
from di_effect_tooling.runtime.shape import int_value
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULTS: RuntimeNamespace
_DOC_NAMING_POLICY_ENV = 'DI_EFFECT_DOC_NAMING_POLICY_PATH'
_DOC_NAMING_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/doc_naming.toml')
_GOVERNANCE_INT_BINDINGS = (('exception_review_window_days', 'review_window_days', 1),)
_PATTERN_BINDINGS = (
    ('general_pattern', 'general'),
    ('ordered_pattern', 'ordered'),
    ('adr_pattern', 'adr'),
    ('release_notes_pattern', 'release_notes'),
    ('forbidden_pattern', 'forbidden'),
)
_EXCEPTION_BINDINGS = (
    (
        'docs_convention_file_exceptions',
        'docs_convention_files',
        'docs_convention_files',
        'name',
        'filename',
    ),
    (
        'repo_convention_file_exceptions',
        'repo_convention_files',
        'repo_convention_files',
        'name',
        'repo_filename',
    ),
    (
        'root_allow_file_exceptions',
        'root_allow_files',
        'root_allow_files',
        'path',
        'root_markdown_path',
    ),
    (
        'ordered_dir_exceptions',
        'ordered_dirs',
        'ordered_dirs',
        'name',
        'dir_segment',
    ),
    (
        'exempt_dir_exceptions',
        'exempt_dirs',
        'exempt_dirs',
        'name',
        'dir_segment',
    ),
)

# ============================================================================
# Public API
# ============================================================================


def build_defaults() -> RuntimeNamespace:
    """Return doc-naming policy defaults as one namespace."""
    values: Dict[str, object] = {}
    _apply_payload(
        values,
        load_toml_policy_strict(
            env_key=_DOC_NAMING_POLICY_ENV,
            default_rel=_DOC_NAMING_POLICY_DEFAULT_PATH,
        ),
    )
    return RuntimeNamespace(**values)


# ============================================================================
# Private Helpers
# ============================================================================


def _with_defaults(table: Dict[str, object], **defaults: object) -> Dict[str, object]:
    resolved = defaults.copy()
    resolved.update(table)
    return resolved


def _bind_pattern_fields(
    namespace: Dict[str, object],
    table: Dict[str, object],
    *,
    section: str,
    bindings: Tuple[Tuple[str, str], ...],
) -> None:
    for target_name, key in bindings:
        namespace[target_name] = as_pattern(table[key], label=f'{section}.{key}')


def _apply_payload(namespace: Dict[str, object], payload: Dict[str, object]) -> None:
    scope = _payload_table(payload, 'scope')
    namespace['governed_root'] = normalize_rel_dir_path(
        _with_defaults(scope, governed_root='docs')['governed_root'],
        label='scope.governed_root',
    )

    governance = _payload_table(payload, 'governance')
    bind_int_fields(
        namespace,
        _with_defaults(governance, review_window_days=30),
        section='governance',
        bindings=_GOVERNANCE_INT_BINDINGS,
    )

    patterns = _payload_table(payload, 'patterns')
    _bind_pattern_fields(
        namespace,
        patterns,
        section='patterns',
        bindings=_PATTERN_BINDINGS,
    )

    allow = _payload_table(payload, 'allow')
    bind_exception_fields(
        namespace,
        allow,
        review_window_days=int_value(namespace.get('exception_review_window_days'), default=30),
        bindings=_EXCEPTION_BINDINGS,
    )
    namespace['exempt_files'] = tuple(cast(Tuple[str, ...], namespace['docs_convention_files']))


def _payload_table(payload: Dict[str, object], key: str) -> Dict[str, object]:
    raw = payload.get(key, {})
    if not isinstance(raw, MappingABC):
        raise TypeError(f'Expected {key} table, got {type(raw).__name__}')
    return mapping_or_empty(raw)


# ============================================================================
# Module State
# ============================================================================

DEFAULTS = build_defaults()

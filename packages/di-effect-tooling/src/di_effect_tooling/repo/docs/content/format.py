"""Doc format policy helpers.

Responsibility: Load documentation format thresholds and allowlists from TOML.
Usage: Import constants in doc format checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Tuple

from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_int_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_string_tuple_fields
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes
from di_effect_tooling.repo.runtime.policy.paths import normalize_rel_path

# ============================================================================
# Types and Constants
# ============================================================================

_DOC_FORMAT_POLICY_ENV = 'DI_EFFECT_DOC_FORMAT_POLICY_PATH'
_DOC_FORMAT_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/doc_format.toml')
_DOC_FORMAT_POLICY_PATH = _DOC_FORMAT_POLICY_DEFAULT_PATH.as_posix()
_LIMIT_BINDINGS = (
    ('DOC_FORMAT_MAX_ISSUES_PER_FILE', 'max_issues_per_file', 1),
    ('DOC_FORMAT_MAX_FILES', 'max_files', 1),
    ('DOC_FORMAT_DEFAULT_MAX_JOBS', 'default_max_jobs', 1),
)
_TABLE_BINDINGS = (
    ('DOC_FORMAT_MIN_TABLE_COLS', 'min_cols', 1),
    ('DOC_FORMAT_MAX_TABLE_COLS', 'max_cols', 1),
    ('DOC_FORMAT_ORDERED_LIST_SUBITEM_INDENT', 'ordered_list_subitem_indent', 1),
)
_LANGUAGE_BINDINGS = (
    ('DOC_FORMAT_ALLOWED_FENCE_LANGS', 'allowed_languages'),
    ('DOC_FORMAT_COMMAND_FENCE_LANGS', 'command_languages'),
)

_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'DOC_FORMAT_MAX_ISSUES_PER_FILE',
    'DOC_FORMAT_MAX_FILES',
    'DOC_FORMAT_DEFAULT_MAX_JOBS',
    'DOC_FORMAT_BASELINE_PATH',
    'DOC_FORMAT_MIN_TABLE_COLS',
    'DOC_FORMAT_MAX_TABLE_COLS',
    'DOC_FORMAT_ORDERED_LIST_SUBITEM_INDENT',
    'DOC_FORMAT_ALLOWED_FENCE_LANGS',
    'DOC_FORMAT_COMMAND_FENCE_LANGS',
    'DOC_FORMAT_BASH_PROMPT_PREFIXES',
    'DOC_FORMAT_POWERSHELL_PROMPT_PREFIXES',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _as_prompt_tuple(raw: object) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        if item:
            values.append(item)
    return tuple(values)


def _as_optional_rel_path(raw: object) -> Optional[Path]:
    if not isinstance(raw, str):
        raise TypeError(f'Expected str path, got {type(raw).__name__}')
    token = normalize_rel_path(raw)
    if not token:
        return None
    return Path(token)


def _apply_payload(namespace: dict, payload: dict) -> None:
    module_globals = namespace
    limits = payload['limits']
    bind_int_fields(
        module_globals,
        limits,
        section='limits',
        bindings=_LIMIT_BINDINGS,
    )
    module_globals['DOC_FORMAT_BASELINE_PATH'] = _as_optional_rel_path(limits['baseline_path'])

    bind_int_fields(
        module_globals,
        payload['tables'],
        section='tables',
        bindings=_TABLE_BINDINGS,
    )

    bind_string_tuple_fields(
        module_globals,
        payload['code_fences'],
        section='code_fences',
        bindings=_LANGUAGE_BINDINGS,
        lower=True,
    )
    code_fences = payload['code_fences']
    module_globals['DOC_FORMAT_BASH_PROMPT_PREFIXES'] = _as_prompt_tuple(
        code_fences['bash_prompt_prefixes']
    )
    module_globals['DOC_FORMAT_POWERSHELL_PROMPT_PREFIXES'] = _as_prompt_tuple(
        code_fences['powershell_prompt_prefixes']
    )


# ============================================================================
# Module State
# ============================================================================

_BOUND_POLICY_VALUES = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=_DOC_FORMAT_POLICY_ENV,
    default_rel=_DOC_FORMAT_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)

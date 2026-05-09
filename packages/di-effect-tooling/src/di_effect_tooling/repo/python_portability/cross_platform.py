"""Cross-platform portability policy helpers.

Responsibility: Load cross-platform portability defaults from policy TOML.
Usage: Import constants in cross-platform portability checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Tuple
from typing import cast

from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_policy_attributes
from di_effect_tooling.repo.runtime.policy.loading import load_toml_policy_strict
from di_effect_tooling.repo.runtime.policy.paths import resolve_policy_path
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple

# ============================================================================
# Types and Constants
# ============================================================================

_CROSS_PLATFORM_PORTABILITY_POLICY_ENV = 'DI_EFFECT_CROSS_PLATFORM_PORTABILITY_POLICY_PATH'
_CROSS_PLATFORM_PORTABILITY_POLICY_DEFAULT_PATH = Path('.config/ci/cross-platform-portability.toml')
_CROSS_PLATFORM_PORTABILITY_POLICY_SOURCE_PATH = resolve_policy_path(
    env_key=_CROSS_PLATFORM_PORTABILITY_POLICY_ENV,
    default_rel=_CROSS_PLATFORM_PORTABILITY_POLICY_DEFAULT_PATH,
).as_posix()
_FIX_PAIR_SIZE = 2
DEFAULTS: Optional[RuntimeNamespace]
_LAZY_POLICY_ATTRIBUTE_NAMES = ('DEFAULTS',)

# ============================================================================
# Private Helpers
# ============================================================================


def _as_fix_pairs(raw: object, *, label: str) -> Tuple[Tuple[str, str], ...]:
    """Return normalized tuple[(old, new), ...] for literal replacement pairs."""
    if not isinstance(raw, list):
        raise TypeError(f'Expected {label} list, got {type(raw).__name__}')
    pairs = []
    for item in raw:
        if not isinstance(item, list) or len(item) != _FIX_PAIR_SIZE:
            raise TypeError(f'Expected {label} list[[old,new],...], got {type(item).__name__}')
        old, new = item
        old_token = require_string(old, field=f'{label}.old', normalize_path=True)
        new_token = require_string(new, field=f'{label}.new', normalize_path=True)
        pairs.append((old_token, new_token))
    return tuple(pairs)


def _as_doc_fix_entries(raw: object, *, label: str) -> Tuple[Tuple[str, str], ...]:
    """Return normalized tuple[(pattern, replacement), ...] from doc-fix tables."""
    if not isinstance(raw, list):
        raise TypeError(f'Expected {label} list, got {type(raw).__name__}')
    entries = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected {label} list[dict], got {type(item).__name__}')
        row = cast(Dict[str, object], item)
        pattern = row.get('pattern')
        replacement = row.get('replacement')
        if not isinstance(pattern, str) or not isinstance(replacement, str):
            raise TypeError(f'Expected {label} rows with pattern:str and replacement:str')
        pattern_text = require_string(pattern, field=f'{label}.pattern')
        entries.append((pattern_text, replacement))
    return tuple(entries)


def _build_defaults(payload: dict) -> RuntimeNamespace:
    scan = payload['scan']
    shebang = payload['shebang']
    paths = payload['paths']
    retired_literals = payload['retired_literals']
    content = payload['content']
    report = payload['report']
    return RuntimeNamespace(
        policy_source_path=_CROSS_PLATFORM_PORTABILITY_POLICY_SOURCE_PATH,
        scan_suffixes=require_string_tuple(
            scan['suffixes'],
            field='scan.suffixes',
        ),
        root_scan_globs=require_string_tuple(
            scan['root_globs'],
            field='scan.root_globs',
        ),
        scan_ignore_prefixes=require_string_tuple(
            scan['ignore_prefixes'],
            field='scan.ignore_prefixes',
            normalize_paths=True,
        ),
        bash_shebang_regex=require_string(
            shebang['regex'],
            field='shebang.regex',
        ),
        shebang_guard_prefixes=require_string_tuple(
            shebang['guard_prefixes'],
            field='shebang.guard_prefixes',
            normalize_paths=True,
        ),
        disallowed_absolute_path_patterns=require_string_tuple(
            paths['disallowed_absolute_path_patterns'],
            field='paths.disallowed_absolute_path_patterns',
        ),
        disallowed_environment_reference_patterns=require_string_tuple(
            paths['disallowed_environment_reference_patterns'],
            field='paths.disallowed_environment_reference_patterns',
        ),
        path_allow_exact_paths=require_string_tuple(
            paths['allow_exact_paths'],
            field='paths.allow_exact_paths',
            normalize_paths=True,
        ),
        retired_literal_fix_pairs=_as_fix_pairs(
            retired_literals['fix_pairs'],
            label='retired_literals.fix_pairs',
        ),
        retired_literal_allow_prefixes=require_string_tuple(
            retired_literals['allow_prefixes'],
            field='retired_literals.allow_prefixes',
            normalize_paths=True,
        ),
        retired_literal_allow_exact_paths=require_string_tuple(
            retired_literals['allow_exact_paths'],
            field='retired_literals.allow_exact_paths',
            normalize_paths=True,
        ),
        platform_agnostic_ci_patterns=require_string_tuple(
            content['platform_agnostic_ci_patterns'],
            field='content.platform_agnostic_ci_patterns',
        ),
        gitleaks_hints_rel_path=require_string(
            content['gitleaks_hints_rel_path'],
            field='content.gitleaks_hints_rel_path',
            normalize_path=True,
        ),
        gitleaks_required_tokens=require_string_tuple(
            content['gitleaks_required_tokens'],
            field='content.gitleaks_required_tokens',
        ),
        justfile_rel_path=require_string(
            content['justfile_rel_path'],
            field='content.justfile_rel_path',
            normalize_path=True,
        ),
        justfile_required_tokens=require_string_tuple(
            content['justfile_required_tokens'],
            field='content.justfile_required_tokens',
        ),
        doc_fix_entries=_as_doc_fix_entries(
            payload['doc_fix'],
            label='doc_fix',
        ),
        default_report_path=require_string(
            report['default_path'],
            field='report.default_path',
            normalize_path=True,
        ),
    )


def _load_default_policy_values() -> Dict[str, object]:
    return {
        'DEFAULTS': _build_defaults(
            load_toml_policy_strict(
                env_key=_CROSS_PLATFORM_PORTABILITY_POLICY_ENV,
                default_rel=_CROSS_PLATFORM_PORTABILITY_POLICY_DEFAULT_PATH,
            )
        )
    }


# ============================================================================
# Module State
# ============================================================================

_BOUND_POLICY_VALUES = bind_lazy_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    values_loader=_load_default_policy_values,
)

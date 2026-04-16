"""Cross-platform compatibility policy helpers.

Responsibility: Load cross-platform compatibility defaults from policy TOML.
Usage: Import constants in cross-platform compatibility checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Tuple
from typing import cast

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path
from di_effect_tooling.repo.policy_loader import resolve_policy_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CROSS_PLATFORM_COMPAT_BASH_SHEBANG_REGEX',
    'CROSS_PLATFORM_COMPAT_DEFAULT_REPORT_PATH',
    'CROSS_PLATFORM_COMPAT_DISALLOWED_ABSOLUTE_PATH_PATTERNS',
    'CROSS_PLATFORM_COMPAT_DISALLOWED_ENVIRONMENT_REFERENCE_PATTERNS',
    'CROSS_PLATFORM_COMPAT_DOC_FIX_ENTRIES',
    'CROSS_PLATFORM_COMPAT_GITLEAKS_HINTS_REL_PATH',
    'CROSS_PLATFORM_COMPAT_GITLEAKS_REQUIRED_TOKENS',
    'CROSS_PLATFORM_COMPAT_JUSTFILE_REL_PATH',
    'CROSS_PLATFORM_COMPAT_JUSTFILE_REQUIRED_TOKENS',
    'CROSS_PLATFORM_COMPAT_LEGACY_ALLOW_EXACT_PATHS',
    'CROSS_PLATFORM_COMPAT_LEGACY_ALLOW_PREFIXES',
    'CROSS_PLATFORM_COMPAT_LEGACY_FIX_PAIRS',
    'CROSS_PLATFORM_COMPAT_PLATFORM_AGNOSTIC_CI_PATTERNS',
    'CROSS_PLATFORM_COMPAT_POLICY_DEFAULT_PATH',
    'CROSS_PLATFORM_COMPAT_POLICY_ENV',
    'CROSS_PLATFORM_COMPAT_POLICY_PATH',
    'CROSS_PLATFORM_COMPAT_POLICY_SOURCE_PATH',
    'CROSS_PLATFORM_COMPAT_PATH_ALLOW_EXACT_PATHS',
    'CROSS_PLATFORM_COMPAT_ROOT_SCAN_GLOBS',
    'CROSS_PLATFORM_COMPAT_SCAN_IGNORE_PREFIXES',
    'CROSS_PLATFORM_COMPAT_SCAN_SUFFIXES',
    'CROSS_PLATFORM_COMPAT_SHEBANG_GUARD_PREFIXES',
]

# ============================================================================
# Types and Constants
# ============================================================================

CROSS_PLATFORM_COMPAT_POLICY_ENV = 'DI_EFFECT_CROSS_PLATFORM_COMPAT_POLICY_PATH'
CROSS_PLATFORM_COMPAT_POLICY_DEFAULT_PATH = Path('.config/ci/cross-platform-compat.toml')
CROSS_PLATFORM_COMPAT_POLICY_PATH = CROSS_PLATFORM_COMPAT_POLICY_DEFAULT_PATH.as_posix()
CROSS_PLATFORM_COMPAT_POLICY_SOURCE_PATH = resolve_policy_path(
    env_key=CROSS_PLATFORM_COMPAT_POLICY_ENV,
    default_rel=CROSS_PLATFORM_COMPAT_POLICY_DEFAULT_PATH,
).as_posix()
_FIX_PAIR_SIZE = 2
CROSS_PLATFORM_COMPAT_SCAN_SUFFIXES = ()  # type: Tuple[str, ...]
CROSS_PLATFORM_COMPAT_ROOT_SCAN_GLOBS = ()  # type: Tuple[str, ...]
CROSS_PLATFORM_COMPAT_SCAN_IGNORE_PREFIXES = ()  # type: Tuple[str, ...]
CROSS_PLATFORM_COMPAT_BASH_SHEBANG_REGEX = ''
CROSS_PLATFORM_COMPAT_SHEBANG_GUARD_PREFIXES = ()  # type: Tuple[str, ...]
CROSS_PLATFORM_COMPAT_DISALLOWED_ABSOLUTE_PATH_PATTERNS = ()  # type: Tuple[str, ...]
CROSS_PLATFORM_COMPAT_DISALLOWED_ENVIRONMENT_REFERENCE_PATTERNS = ()  # type: Tuple[str, ...]
CROSS_PLATFORM_COMPAT_PATH_ALLOW_EXACT_PATHS = ()  # type: Tuple[str, ...]
CROSS_PLATFORM_COMPAT_LEGACY_FIX_PAIRS = ()  # type: Tuple[Tuple[str, str], ...]
CROSS_PLATFORM_COMPAT_LEGACY_ALLOW_PREFIXES = ()  # type: Tuple[str, ...]
CROSS_PLATFORM_COMPAT_LEGACY_ALLOW_EXACT_PATHS = ()  # type: Tuple[str, ...]
CROSS_PLATFORM_COMPAT_PLATFORM_AGNOSTIC_CI_PATTERNS = ()  # type: Tuple[str, ...]
CROSS_PLATFORM_COMPAT_DOC_FIX_ENTRIES = ()  # type: Tuple[Tuple[str, str], ...]
CROSS_PLATFORM_COMPAT_GITLEAKS_HINTS_REL_PATH = ''
CROSS_PLATFORM_COMPAT_GITLEAKS_REQUIRED_TOKENS = ()  # type: Tuple[str, ...]
CROSS_PLATFORM_COMPAT_JUSTFILE_REL_PATH = ''
CROSS_PLATFORM_COMPAT_JUSTFILE_REQUIRED_TOKENS = ()  # type: Tuple[str, ...]
CROSS_PLATFORM_COMPAT_DEFAULT_REPORT_PATH = ''

# ============================================================================
# Private Helpers
# ============================================================================


def _as_required_string(raw: object, *, label: str, normalize_path: bool = False) -> str:
    """Return normalized required string from policy payload.

    Args:
        raw (object): Input raw.
        label (str): Input label.
        normalize_path (bool): Input normalize path.

    Returns:
        str: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
        ValueError: Raised when the operation fails.
    """
    if not isinstance(raw, str):
        raise TypeError(f'Expected {label} str, got {type(raw).__name__}')
    token = normalize_rel_path(raw) if normalize_path else raw.strip()
    if not token:
        raise ValueError(f'{label} must be non-empty')
    return token


def _as_string_tuple(raw: object, *, label: str, normalize_paths: bool = False) -> Tuple[str, ...]:
    """Return normalized tuple of strings from a TOML list.

    Args:
        raw (object): Input raw.
        label (str): Input label.
        normalize_paths (bool): Input normalize paths.

    Returns:
        Tuple[str, ...]: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
    """
    if not isinstance(raw, list):
        raise TypeError(f'Expected {label} list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected {label} list[str], got {type(item).__name__}')
        token = normalize_rel_path(item) if normalize_paths else item.strip()
        if token:
            values.append(token)
    return tuple(values)


def _as_fix_pairs(raw: object, *, label: str) -> Tuple[Tuple[str, str], ...]:
    """Return normalized tuple[(old, new), ...] for literal replacement pairs.

    Args:
        raw (object): Input raw.
        label (str): Input label.

    Returns:
        Tuple[Tuple[str, str], ...]: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
        ValueError: Raised when the operation fails.
    """
    if not isinstance(raw, list):
        raise TypeError(f'Expected {label} list, got {type(raw).__name__}')
    pairs = []
    for item in raw:
        if not isinstance(item, list) or len(item) != _FIX_PAIR_SIZE:
            raise TypeError(f'Expected {label} list[[old,new],...], got {type(item).__name__}')
        old, new = item
        if not isinstance(old, str) or not isinstance(new, str):
            raise TypeError(f'Expected {label} entries as pair[str,str]')
        old_token = normalize_rel_path(old)
        new_token = normalize_rel_path(new)
        if not old_token or not new_token:
            raise ValueError(f'{label} entries must be non-empty')
        pairs.append((old_token, new_token))
    return tuple(pairs)


def _as_doc_fix_entries(raw: object, *, label: str) -> Tuple[Tuple[str, str], ...]:
    """Return normalized tuple[(pattern, replacement), ...] from doc-fix tables.

    Args:
        raw (object): Input raw.
        label (str): Input label.

    Returns:
        Tuple[Tuple[str, str], ...]: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
        ValueError: Raised when the operation fails.
    """
    if not isinstance(raw, list):
        raise TypeError(f'Expected {label} list, got {type(raw).__name__}')
    entries = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected {label} list[dict], got {type(item).__name__}')
        item_mapping = cast(Dict[str, object], item)
        pattern = item_mapping.get('pattern')
        replacement = item_mapping.get('replacement')
        if not isinstance(pattern, str) or not isinstance(replacement, str):
            raise TypeError(f'Expected {label} rows with pattern:str and replacement:str')
        pattern_text = pattern.strip()
        if not pattern_text:
            raise ValueError(f'{label}.pattern must be non-empty')
        entries.append((pattern_text, replacement))
    return tuple(entries)


def _apply_payload(payload: dict) -> bool:
    """Apply policy payload values into module constants.

    Args:
        payload (dict): Parsed policy payload.

    Returns:
        bool: True when the payload has been applied.
    """
    global CROSS_PLATFORM_COMPAT_SCAN_SUFFIXES  # noqa: PLW0603
    global CROSS_PLATFORM_COMPAT_ROOT_SCAN_GLOBS  # noqa: PLW0603
    global CROSS_PLATFORM_COMPAT_SCAN_IGNORE_PREFIXES  # noqa: PLW0603
    global CROSS_PLATFORM_COMPAT_BASH_SHEBANG_REGEX  # noqa: PLW0603
    global CROSS_PLATFORM_COMPAT_SHEBANG_GUARD_PREFIXES  # noqa: PLW0603
    global CROSS_PLATFORM_COMPAT_DISALLOWED_ABSOLUTE_PATH_PATTERNS  # noqa: PLW0603
    global CROSS_PLATFORM_COMPAT_DISALLOWED_ENVIRONMENT_REFERENCE_PATTERNS  # noqa: PLW0603
    global CROSS_PLATFORM_COMPAT_PATH_ALLOW_EXACT_PATHS  # noqa: PLW0603
    global CROSS_PLATFORM_COMPAT_LEGACY_FIX_PAIRS  # noqa: PLW0603
    global CROSS_PLATFORM_COMPAT_LEGACY_ALLOW_PREFIXES  # noqa: PLW0603
    global CROSS_PLATFORM_COMPAT_LEGACY_ALLOW_EXACT_PATHS  # noqa: PLW0603
    global CROSS_PLATFORM_COMPAT_PLATFORM_AGNOSTIC_CI_PATTERNS  # noqa: PLW0603
    global CROSS_PLATFORM_COMPAT_DOC_FIX_ENTRIES  # noqa: PLW0603
    global CROSS_PLATFORM_COMPAT_GITLEAKS_HINTS_REL_PATH  # noqa: PLW0603
    global CROSS_PLATFORM_COMPAT_GITLEAKS_REQUIRED_TOKENS  # noqa: PLW0603
    global CROSS_PLATFORM_COMPAT_JUSTFILE_REL_PATH  # noqa: PLW0603
    global CROSS_PLATFORM_COMPAT_JUSTFILE_REQUIRED_TOKENS  # noqa: PLW0603
    global CROSS_PLATFORM_COMPAT_DEFAULT_REPORT_PATH  # noqa: PLW0603

    scan = payload['scan']
    CROSS_PLATFORM_COMPAT_SCAN_SUFFIXES = _as_string_tuple(
        scan['suffixes'],
        label='scan.suffixes',
    )
    CROSS_PLATFORM_COMPAT_ROOT_SCAN_GLOBS = _as_string_tuple(
        scan['root_globs'],
        label='scan.root_globs',
    )
    CROSS_PLATFORM_COMPAT_SCAN_IGNORE_PREFIXES = _as_string_tuple(
        scan['ignore_prefixes'],
        label='scan.ignore_prefixes',
        normalize_paths=True,
    )

    shebang = payload['shebang']
    CROSS_PLATFORM_COMPAT_BASH_SHEBANG_REGEX = _as_required_string(
        shebang['regex'],
        label='shebang.regex',
    )
    CROSS_PLATFORM_COMPAT_SHEBANG_GUARD_PREFIXES = _as_string_tuple(
        shebang['guard_prefixes'],
        label='shebang.guard_prefixes',
        normalize_paths=True,
    )

    paths = payload['paths']
    CROSS_PLATFORM_COMPAT_DISALLOWED_ABSOLUTE_PATH_PATTERNS = _as_string_tuple(
        paths['disallowed_absolute_path_patterns'],
        label='paths.disallowed_absolute_path_patterns',
    )
    CROSS_PLATFORM_COMPAT_DISALLOWED_ENVIRONMENT_REFERENCE_PATTERNS = _as_string_tuple(
        paths['disallowed_environment_reference_patterns'],
        label='paths.disallowed_environment_reference_patterns',
    )
    CROSS_PLATFORM_COMPAT_PATH_ALLOW_EXACT_PATHS = _as_string_tuple(
        paths['allow_exact_paths'],
        label='paths.allow_exact_paths',
        normalize_paths=True,
    )

    legacy = payload['legacy']
    CROSS_PLATFORM_COMPAT_LEGACY_FIX_PAIRS = _as_fix_pairs(
        legacy['fix_pairs'],
        label='legacy.fix_pairs',
    )
    CROSS_PLATFORM_COMPAT_LEGACY_ALLOW_PREFIXES = _as_string_tuple(
        legacy['allow_prefixes'],
        label='legacy.allow_prefixes',
        normalize_paths=True,
    )
    CROSS_PLATFORM_COMPAT_LEGACY_ALLOW_EXACT_PATHS = _as_string_tuple(
        legacy['allow_exact_paths'],
        label='legacy.allow_exact_paths',
        normalize_paths=True,
    )

    content = payload['content']
    CROSS_PLATFORM_COMPAT_PLATFORM_AGNOSTIC_CI_PATTERNS = _as_string_tuple(
        content['platform_agnostic_ci_patterns'],
        label='content.platform_agnostic_ci_patterns',
    )
    CROSS_PLATFORM_COMPAT_GITLEAKS_HINTS_REL_PATH = _as_required_string(
        content['gitleaks_hints_rel_path'],
        label='content.gitleaks_hints_rel_path',
        normalize_path=True,
    )
    CROSS_PLATFORM_COMPAT_GITLEAKS_REQUIRED_TOKENS = _as_string_tuple(
        content['gitleaks_required_tokens'],
        label='content.gitleaks_required_tokens',
    )
    CROSS_PLATFORM_COMPAT_JUSTFILE_REL_PATH = _as_required_string(
        content['justfile_rel_path'],
        label='content.justfile_rel_path',
        normalize_path=True,
    )
    CROSS_PLATFORM_COMPAT_JUSTFILE_REQUIRED_TOKENS = _as_string_tuple(
        content['justfile_required_tokens'],
        label='content.justfile_required_tokens',
    )

    CROSS_PLATFORM_COMPAT_DOC_FIX_ENTRIES = _as_doc_fix_entries(
        payload['doc_fix'],
        label='doc_fix',
    )

    report = payload['report']
    CROSS_PLATFORM_COMPAT_DEFAULT_REPORT_PATH = _as_required_string(
        report['default_path'],
        label='report.default_path',
        normalize_path=True,
    )
    return True


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=CROSS_PLATFORM_COMPAT_POLICY_ENV,
    default_rel=CROSS_PLATFORM_COMPAT_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)

"""Section-governance policy defaults and registry loaders.

Responsibility: load section-governance defaults, policy config, and exception registries.
Usage: imported by the section-governance CLI and repo helpers that need canonical policy state.
Boundary: filesystem reads only; no process execution or network access.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from datetime import date
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_compat.datetime import date_fromisoformat
from di_effect_core.exceptions.config import ConfigError
from di_effect_stdlib.config.loaders.files import load_toml_file
from di_effect_tooling.repo.policy_loader import normalize_rel_path
from di_effect_tooling.repo.section_governance_registry_models import Policy
from di_effect_tooling.repo.section_governance_registry_models import SectionException
from di_effect_tooling.repo.section_governance_rule_models import Profile
from di_effect_tooling.repo.section_governance_rule_models import RuleSet

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'SECTION_GOVERNANCE_CONFIG_DEFAULT_PATH',
    'SECTION_GOVERNANCE_EXCEPTION_REGISTRY_DEFAULT_PATH',
    'SECTION_GOVERNANCE_EXCEPTIONS_DEFAULT_PATH',
    'SECTION_GOVERNANCE_POLICY_DEFAULT_PATH',
    'SECTION_GOVERNANCE_POLICY_ENV',
    'SECTION_GOVERNANCE_POLICY_PATH',
    'SECTION_GOVERNANCE_ROOT_CRITICAL_PROFILE',
    'SECTION_GOVERNANCE_TREND_BASELINE_DEFAULT_PATH',
    'load_exceptions',
    'load_policy',
    'resolve_env_policy_defaults',
]

# ============================================================================
# Types and Constants
# ============================================================================

SECTION_GOVERNANCE_POLICY_ENV = 'DI_EFFECT_SECTION_GOVERNANCE_POLICY_PATH'
SECTION_GOVERNANCE_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/section_governance.toml')
SECTION_GOVERNANCE_POLICY_PATH = SECTION_GOVERNANCE_POLICY_DEFAULT_PATH.as_posix()
SECTION_GOVERNANCE_CONFIG_DEFAULT_PATH = SECTION_GOVERNANCE_POLICY_DEFAULT_PATH.as_posix()
SECTION_GOVERNANCE_EXCEPTION_REGISTRY_DEFAULT_PATH = (
    '.config/tooling/repo/section_governance_exceptions.toml'
)
SECTION_GOVERNANCE_EXCEPTIONS_DEFAULT_PATH = SECTION_GOVERNANCE_EXCEPTION_REGISTRY_DEFAULT_PATH
SECTION_GOVERNANCE_TREND_BASELINE_DEFAULT_PATH = None
SECTION_GOVERNANCE_ROOT_CRITICAL_PROFILE = 'root-critical'
DEFAULT_MARKDOWN_SUFFIXES = ('.md', '.markdown', '.mdx')
KNOWN_RULE_CODES = frozenset(
    {
        'trailing_whitespace',
        'blank_after_divider',
        'blank_before_divider',
        'header_prefix_space',
        'closing_divider_mismatch',
        'divider_char',
        'divider_length',
        'min_section_blocks',
        'missing_required_section',
        'section_order',
        'read_error',
        'write_error',
    }
)
_FALLBACK_PROFILE = Profile(
    name='fallback',
    patterns=(),
    files=(),
    divider_char=None,
    divider_length=None,
    min_section_blocks=0,
    required_sections=(),
    section_order=(),
    bootstrap_sections=(),
)

# ============================================================================
# Public API
# ============================================================================


def load_policy(config_path: Path) -> Policy:
    """Load section-governance policy from one TOML config path.

    Args:
        config_path (Path): TOML policy file path.

    Returns:
        Policy: Loaded and normalized section-governance policy.
    """
    payload = _read_toml(config_path)
    meta_table = _as_table(payload.get('meta'))
    scan_table = _as_table(payload.get('scan'))
    rules_table = _as_table(payload.get('rules'))

    include_globs = _normalize_globs(_as_string_tuple(scan_table.get('include_globs')))
    exclude_globs = _normalize_globs(_as_string_tuple(scan_table.get('exclude_globs')))
    markdown_suffixes = tuple(
        suffix.lower()
        for suffix in _as_string_tuple(scan_table.get('markdown_suffixes'))
        if suffix.strip()
    )
    if not markdown_suffixes:
        markdown_suffixes = DEFAULT_MARKDOWN_SUFFIXES

    allowed_chars = tuple(
        char for char in str(rules_table.get('allowed_divider_chars', '=-')).strip() if char
    )
    if not allowed_chars:
        allowed_chars = ('=', '-')

    policy_rules = RuleSet(
        trim_trailing_whitespace=_as_bool(rules_table.get('trim_trailing_whitespace'), True),
        normalize_header_prefix_space=_as_bool(
            rules_table.get('normalize_header_prefix_space'),
            True,
        ),
        forbid_blank_between_divider_and_header=_as_bool(
            rules_table.get('forbid_blank_between_divider_and_header'),
            True,
        ),
        forbid_blank_between_header_and_divider=_as_bool(
            rules_table.get('forbid_blank_between_header_and_divider'),
            True,
        ),
        normalize_final_newline=_as_bool(rules_table.get('normalize_final_newline'), True),
        enforce_consistent_divider_style=_as_bool(
            rules_table.get('enforce_consistent_divider_style'),
            True,
        ),
        min_divider_length=_as_non_negative_int(rules_table.get('min_divider_length'), default=10),
        allowed_divider_chars=allowed_chars,
    )
    return Policy(
        include_globs=include_globs,
        exclude_globs=exclude_globs,
        markdown_suffixes=markdown_suffixes,
        rules=policy_rules,
        profiles=_load_profiles(payload),
        fallback_profile=_FALLBACK_PROFILE,
        default_exceptions_path=(
            _as_optional_rel_path(meta_table.get('exception_registry'))
            or SECTION_GOVERNANCE_EXCEPTION_REGISTRY_DEFAULT_PATH
        ),
        trend_baseline_path=_as_optional_rel_path(meta_table.get('trend_baseline')),
        root_critical_profile=(
            _as_optional_name(meta_table.get('root_critical_profile'))
            or SECTION_GOVERNANCE_ROOT_CRITICAL_PROFILE
        ),
    )


def load_exceptions(
    path: Path,
    *,
    default_path: Optional[Path] = None,
) -> Tuple[Tuple[SectionException, ...], Tuple[str, ...]]:
    """Load scoped section-governance exceptions from one registry path.

    Args:
        path (Path): Exception registry file path to load.
        default_path (Optional[Path]): Canonical default registry path used for missing-file rules.

    Returns:
        Tuple[Tuple[SectionException, ...], Tuple[str, ...]]: Parsed exceptions and load issues.
    """
    if not path.is_file():
        if _paths_match(path, default_path):
            return (), ()
        return (), (f'missing exception registry: {path.as_posix()}',)

    try:
        payload = _read_toml(path)
    except (TypeError, ValueError) as exc:
        return (), (str(exc),)

    raw_entries = payload.get('exceptions')
    if raw_entries is None:
        return (), ()
    if not isinstance(raw_entries, list):
        return (), (f'exception registry must use [[exceptions]] list: {path.as_posix()}',)

    entries: List[SectionException] = []
    issues: List[str] = []
    today = datetime.now(timezone.utc).date()
    for index, raw in enumerate(raw_entries, start=1):
        entry, issue = _parse_exception_entry(raw, index=index, today=today)
        if issue is not None:
            issues.append(issue)
            continue
        if entry is not None:
            entries.append(entry)

    return tuple(entries), tuple(issues)


def resolve_env_policy_defaults() -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """Resolve default-path overrides from an explicit external policy file.

    Returns:
        Tuple[Optional[str], Optional[str], Optional[str]]: Override values for the exception
            registry path, trend baseline path, and root-critical profile. Each item is ``None``
            when no explicit override is active.
    """
    raw = os.environ.get(SECTION_GOVERNANCE_POLICY_ENV, '').strip()
    if not raw:
        return None, None, None
    try:
        policy = load_policy(Path(raw).expanduser())
    except (OSError, TypeError, ValueError, ConfigError):
        return None, None, None
    return (
        policy.default_exceptions_path,
        policy.trend_baseline_path,
        policy.root_critical_profile,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _as_table(value: object) -> dict:
    """Return a dict payload when the input is table-shaped.

    Args:
        value (object): Raw TOML value to normalize.

    Returns:
        dict: Table payload when ``value`` is a mapping, otherwise an empty dict.
    """
    if isinstance(value, dict):
        return value
    return {}


def _normalize_globs(values: Tuple[str, ...]) -> Tuple[str, ...]:
    """Return normalized glob values in stable order.

    Args:
        values (Tuple[str, ...]): Raw glob values from config.

    Returns:
        Tuple[str, ...]: Deduplicated normalized glob patterns.
    """
    globs: List[str] = []
    seen = set()
    for value in values:
        token = value.strip().replace('\\', '/')
        if not token:
            continue
        lowered = token.lower()
        if lowered in seen:
            continue
        seen.add(lowered)
        globs.append(token)
    return tuple(globs)


def _as_string_tuple(value: object) -> Tuple[str, ...]:
    """Return a tuple of normalized string values.

    Args:
        value (object): Raw TOML value to normalize.

    Returns:
        Tuple[str, ...]: Trimmed string items when ``value`` is a list.
    """
    if not isinstance(value, list):
        return ()
    items: List[str] = []
    for raw in value:
        if not isinstance(raw, str):
            continue
        token = raw.strip()
        if token:
            items.append(token)
    return tuple(items)


def _as_lower_string_tuple(value: object) -> Tuple[str, ...]:
    """Return lower-cased tuple of normalized string values.

    Args:
        value (object): Raw TOML value to normalize.

    Returns:
        Tuple[str, ...]: Lower-cased normalized string items.
    """
    return tuple(item.lower() for item in _as_string_tuple(value))


def _as_optional_char(value: object) -> Optional[str]:
    """Return a normalized optional divider char.

    Args:
        value (object): Raw divider-char value.

    Returns:
        Optional[str]: One-character divider override, or ``None`` when invalid.
    """
    if not isinstance(value, str):
        return None
    token = value.strip()
    if len(token) != 1:
        return None
    return token


def _as_optional_int(value: object) -> Optional[int]:
    """Return a positive optional integer.

    Args:
        value (object): Raw integer-like value.

    Returns:
        Optional[int]: Positive integer value, or ``None`` when invalid.
    """
    if not isinstance(value, int):
        return None
    if value <= 0:
        return None
    return value


def _as_non_negative_int(value: object, default: int = 0) -> int:
    """Return a non-negative integer with default fallback.

    Args:
        value (object): Raw integer-like value.
        default (int): Fallback integer when ``value`` is invalid.

    Returns:
        int: Non-negative integer value.
    """
    if isinstance(value, int) and value >= 0:
        return value
    return default


def _as_bool(value: object, default: bool) -> bool:
    """Return boolean value with default fallback.

    Args:
        value (object): Raw boolean-like value.
        default (bool): Fallback boolean when ``value`` is invalid.

    Returns:
        bool: Normalized boolean value.
    """
    if isinstance(value, bool):
        return value
    return default


def _read_toml(path: Path) -> dict:
    """Read a TOML payload from disk.

    Args:
        path (Path): TOML file path to load.

    Returns:
        dict: Parsed TOML payload.

    Raises:
        ValueError: Raised when the file cannot be loaded as TOML.
        TypeError: Raised when the parsed payload is not a TOML object.
    """
    try:
        payload = load_toml_file(str(path))
    except ConfigError as exc:
        raise ValueError(f'Unable to read governance config {path}: {exc}') from exc
    if not isinstance(payload, dict):
        raise TypeError(f'Governance config must be a TOML object: {path}')
    return payload


def _load_profiles(payload: dict) -> Tuple[Profile, ...]:
    """Load profile definitions from parsed TOML payload.

    Args:
        payload (dict): Parsed TOML policy payload.

    Returns:
        Tuple[Profile, ...]: Loaded profile models in source order.
    """
    raw_profiles = payload.get('profiles')
    if not isinstance(raw_profiles, list):
        return ()
    profiles: List[Profile] = []
    for raw in raw_profiles:
        if not isinstance(raw, dict):
            continue
        name = raw.get('name')
        if not isinstance(name, str) or not name.strip():
            continue
        profiles.append(
            Profile(
                name=name.strip(),
                patterns=_normalize_globs(_as_string_tuple(raw.get('patterns'))),
                files=_normalize_globs(_as_string_tuple(raw.get('files'))),
                divider_char=_as_optional_char(raw.get('divider_char')),
                divider_length=_as_optional_int(raw.get('divider_length')),
                min_section_blocks=_as_non_negative_int(raw.get('min_section_blocks')),
                required_sections=_as_string_tuple(raw.get('required_sections')),
                section_order=_as_string_tuple(raw.get('section_order')),
                bootstrap_sections=_as_string_tuple(raw.get('bootstrap_sections')),
            )
        )
    return tuple(profiles)


def _parse_iso_date(raw: object) -> Optional[date]:
    """Parse a strict YYYY-MM-DD date string.

    Args:
        raw (object): Raw date token from config.

    Returns:
        Optional[date]: Parsed date, or ``None`` when invalid.
    """
    if not isinstance(raw, str):
        return None
    token = raw.strip()
    if not token:
        return None
    try:
        return date_fromisoformat(token)
    except ValueError:
        return None


def _paths_match(path: Path, other: Optional[Path]) -> bool:
    """Return whether two paths point at the same normalized location.

    Args:
        path (Path): First path to compare.
        other (Optional[Path]): Second path to compare.

    Returns:
        bool: True when both paths resolve to the same location.
    """
    if other is None:
        return False
    try:
        return path.resolve(strict=False) == other.resolve(strict=False)
    except OSError:
        return path.as_posix() == other.as_posix()


def _as_optional_rel_path(raw: object) -> Optional[str]:
    """Return normalized optional relative path token.

    Args:
        raw (object): Raw path token from config.

    Returns:
        Optional[str]: Normalized relative path, or ``None`` when invalid.
    """
    if not isinstance(raw, str):
        return None
    token = normalize_rel_path(raw)
    return token or None


def _as_optional_name(raw: object) -> Optional[str]:
    """Return normalized optional profile name.

    Args:
        raw (object): Raw profile-name token from config.

    Returns:
        Optional[str]: Trimmed profile name, or ``None`` when invalid.
    """
    if not isinstance(raw, str):
        return None
    token = raw.strip()
    return token or None


def _parse_exception_entry(
    raw: object,
    *,
    index: int,
    today: date,
) -> Tuple[Optional[SectionException], Optional[str]]:
    """Parse one exception entry and return either the model or one issue.

    Args:
        raw (object): Raw exception entry from the TOML list.
        index (int): One-based entry index for diagnostics.
        today (date): Current UTC date used for expiration checks.

    Returns:
        Tuple[Optional[SectionException], Optional[str]]: Parsed exception model or validation
            issue.
    """
    if not isinstance(raw, dict):
        return None, f'exceptions[{index}] must be a TOML table'
    fields, issue = _extract_exception_fields(raw, index=index)
    if issue is not None:
        return None, issue
    if fields is None:
        return None, None

    normalized_path, owner, reason, expires_on, profiles, rules = fields
    expiry_issue = _validate_exception_expiry(
        index=index,
        normalized_path=normalized_path,
        expires_on=expires_on,
        today=today,
    )
    if expiry_issue is not None:
        return None, expiry_issue

    rule_issue = _validate_exception_rules(index=index, rules=rules)
    if rule_issue is not None:
        return None, rule_issue
    return (
        SectionException(
            path=normalized_path,
            owner=owner,
            reason=reason,
            expires_on=expires_on,
            profiles=_unique_values(profiles),
            rules=_unique_values(rules),
        ),
        None,
    )


def _extract_exception_fields(
    raw: dict,
    *,
    index: int,
) -> Tuple[Optional[Tuple[str, str, str, date, Tuple[str, ...], Tuple[str, ...]]], Optional[str]]:
    """Extract normalized exception fields from one raw TOML table.

    Args:
        raw (dict): Raw exception table from TOML.
        index (int): One-based entry index for diagnostics.

    Returns:
        Tuple[Optional[Tuple[str, str, str, date, Tuple[str, ...], Tuple[str, ...]]], Optional[str]]:
            Normalized exception fields or one validation issue.
    """
    identity, issue = _extract_exception_identity(raw, index=index)
    if issue is not None:
        return None, issue
    if identity is None:
        return None, None
    raw_path, owner, reason = identity

    expires_on = _parse_iso_date(raw.get('expires_on'))
    if expires_on is None:
        return (
            None,
            f'exceptions[{index}] invalid expires_on (expected YYYY-MM-DD): {raw.get("expires_on")!r}',
        )

    return (
        (
            _normalize_exception_path(raw_path),
            owner,
            reason,
            expires_on,
            _as_lower_string_tuple(raw.get('profiles')),
            _as_lower_string_tuple(raw.get('rules')),
        ),
        None,
    )


def _extract_exception_identity(
    raw: dict,
    *,
    index: int,
) -> Tuple[Optional[Tuple[str, str, str]], Optional[str]]:
    """Extract required path, owner, and reason fields for one exception entry.

    Args:
        raw (dict): Raw exception table from TOML.
        index (int): One-based entry index for diagnostics.

    Returns:
        Tuple[Optional[Tuple[str, str, str]], Optional[str]]: Extracted identity tuple or one
            validation issue.
    """
    raw_path, issue = _require_non_empty_string(raw, 'path', index=index)
    if issue is not None:
        return None, issue
    owner, issue = _require_non_empty_string(raw, 'owner', index=index)
    if issue is not None:
        return None, issue
    reason, issue = _require_non_empty_string(raw, 'reason', index=index)
    if issue is not None:
        return None, issue
    if raw_path is None or owner is None or reason is None:
        return None, 'exceptions[{0}] missing required string field state'.format(index)
    return (raw_path, owner, reason), None


def _require_non_empty_string(
    raw: dict,
    field: str,
    *,
    index: int,
) -> Tuple[Optional[str], Optional[str]]:
    """Return one required trimmed string field or its validation issue.

    Args:
        raw (dict): Raw exception table from TOML.
        field (str): Required field name.
        index (int): One-based entry index for diagnostics.

    Returns:
        Tuple[Optional[str], Optional[str]]: Trimmed field value or a validation issue.
    """
    value = raw.get(field)
    if not isinstance(value, str) or not value.strip():
        return None, f'exceptions[{index}] missing required string field: {field}'
    return value.strip(), None


def _normalize_exception_path(raw_path: str) -> str:
    """Return one normalized exception path token.

    Args:
        raw_path (str): Raw path token from the exception registry.

    Returns:
        str: Normalized slash-separated exception path.
    """
    normalized_path = raw_path.replace('\\', '/')
    if normalized_path.startswith('./'):
        return normalized_path[2:]
    return normalized_path


def _validate_exception_expiry(
    *,
    index: int,
    normalized_path: str,
    expires_on: date,
    today: date,
) -> Optional[str]:
    """Return expiration issue when one exception is already stale.

    Args:
        index (int): One-based entry index for diagnostics.
        normalized_path (str): Normalized exception path.
        expires_on (date): Exception expiration date.
        today (date): Current UTC date used for comparison.

    Returns:
        Optional[str]: Expiration issue message, or ``None`` when still valid.
    """
    if expires_on >= today:
        return None
    return 'exceptions[{0}] expired on {1}: {2}'.format(
        index,
        expires_on.isoformat(),
        normalized_path,
    )


def _validate_exception_rules(
    *,
    index: int,
    rules: Tuple[str, ...],
) -> Optional[str]:
    """Return rule-code issue when one exception references unknown checks.

    Args:
        index (int): One-based entry index for diagnostics.
        rules (Tuple[str, ...]): Referenced rule codes from the exception entry.

    Returns:
        Optional[str]: Validation issue for unknown rules, or ``None`` when valid.
    """
    unknown_rules = sorted(rule for rule in rules if rule not in KNOWN_RULE_CODES)
    if not unknown_rules:
        return None
    return 'exceptions[{0}] unknown rule code(s): {1}'.format(
        index,
        ', '.join(unknown_rules),
    )


def _unique_values(values: Tuple[str, ...]) -> Tuple[str, ...]:
    """Return unique values while preserving original order.

    Args:
        values (Tuple[str, ...]): Input values that may contain duplicates.

    Returns:
        Tuple[str, ...]: Values deduplicated in original order.
    """
    return tuple(dict.fromkeys(values))

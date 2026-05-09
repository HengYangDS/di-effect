"""Section-governance policy loading surface.

Responsibility: Load canonical section-governance policy defaults, policy files, and exception registries.
Usage: Import from `di_effect_tooling.repo.section_governance.policy.loading` when one surface is needed.
Boundary: Filesystem reads only for explicit policy paths; no process execution or network access.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from datetime import date
from pathlib import Path
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_compat.stdlib.datetime import date_fromisoformat
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_stdlib.runtime.time import utc_today
from di_effect_tooling.repo.runtime.policy.paths import normalize_rel_path
from di_effect_tooling.repo.section_governance.model.exception import SectionException
from di_effect_tooling.repo.section_governance.model.policy import Policy
from di_effect_tooling.repo.section_governance.model.rules import Profile
from di_effect_tooling.repo.section_governance.model.rules import RuleSet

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
_DEFAULT_MARKDOWN_SUFFIXES = ('.md', '.markdown', '.mdx')
_FALLBACK_PROFILE = Profile(
    name='fallback',
    patterns=(),
    files=(),
    route_exclusive=False,
    divider_char=None,
    divider_length=None,
    min_section_blocks=0,
    required_sections=(),
    section_order=(),
    bootstrap_sections=(),
)
_KNOWN_RULE_CODES = frozenset(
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

# ============================================================================
# Public API
# ============================================================================


def load_policy(config_path: Path) -> Policy:
    """Load section-governance policy from one TOML config path."""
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
        markdown_suffixes = _DEFAULT_MARKDOWN_SUFFIXES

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
    profiles = _load_profiles(payload)
    return Policy(
        include_globs=include_globs,
        exclude_globs=exclude_globs,
        markdown_suffixes=markdown_suffixes,
        rules=policy_rules,
        profiles=profiles,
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
    """Load scoped section-governance exceptions from one registry path."""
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
    today = utc_today()
    for index, raw in enumerate(raw_entries, start=1):
        entry, issue = _parse_exception_entry(raw, index=index, today=today)
        if issue is not None:
            issues.append(issue)
            continue
        if entry is not None:
            entries.append(entry)

    return tuple(entries), tuple(issues)


def resolve_env_policy_defaults() -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """Resolve default-path overrides from an explicit external policy file."""
    raw = os.environ.get(SECTION_GOVERNANCE_POLICY_ENV, '').strip()
    if not raw:
        return None, None, None
    try:
        policy = load_policy(Path(raw).expanduser())
    except (OSError, TypeError, ValueError):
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
    if isinstance(value, dict):
        return value
    return {}


def _normalize_globs(values: Tuple[str, ...]) -> Tuple[str, ...]:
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


def _as_non_negative_int(value: object, default: int = 0) -> int:
    if isinstance(value, int) and value >= 0:
        return value
    return default


def _as_bool(value: object, default: bool) -> bool:
    if isinstance(value, bool):
        return value
    return default


def _read_toml(path: Path) -> dict:
    """Read a TOML payload from disk."""
    try:
        return load_toml_mapping(path, encoding='utf-8')
    except (OSError, TypeError, ValueError) as exc:
        raise ValueError(f'Unable to read governance config {path}: {exc}') from exc


def _load_profiles(payload: dict) -> Tuple[Profile, ...]:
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
                route_exclusive=_as_bool(raw.get('route_exclusive'), False),
                divider_char=_as_optional_char(raw.get('divider_char')),
                divider_length=_as_optional_int(raw.get('divider_length')),
                min_section_blocks=_as_non_negative_int(raw.get('min_section_blocks')),
                required_sections=_as_string_tuple(raw.get('required_sections')),
                section_order=_as_string_tuple(raw.get('section_order')),
                bootstrap_sections=_as_string_tuple(raw.get('bootstrap_sections')),
                exclude_files=_normalize_globs(_as_string_tuple(raw.get('exclude_files'))),
                exclude_patterns=_normalize_globs(_as_string_tuple(raw.get('exclude_patterns'))),
            )
        )
    return tuple(profiles)


def _paths_match(path: Path, other: Optional[Path]) -> bool:
    if other is None:
        return False
    try:
        return path.resolve(strict=False) == other.resolve(strict=False)
    except OSError:
        return path.as_posix() == other.as_posix()


def _as_optional_rel_path(raw: object) -> Optional[str]:
    if not isinstance(raw, str):
        return None
    token = normalize_rel_path(raw)
    return token or None


def _as_optional_name(raw: object) -> Optional[str]:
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


def _as_lower_string_tuple(value: object) -> Tuple[str, ...]:
    return tuple(item.lower() for item in _as_string_tuple(value))


def _as_optional_char(value: object) -> Optional[str]:
    if not isinstance(value, str):
        return None
    token = value.strip()
    if len(token) != 1:
        return None
    return token


def _as_optional_int(value: object) -> Optional[int]:
    if not isinstance(value, int):
        return None
    if value <= 0:
        return None
    return value


def _parse_iso_date(raw: object) -> Optional[date]:
    if not isinstance(raw, str):
        return None
    token = raw.strip()
    if not token:
        return None
    try:
        return date_fromisoformat(token)
    except ValueError:
        return None


def _extract_exception_fields(
    raw: dict,
    *,
    index: int,
) -> Tuple[Optional[Tuple[str, str, str, date, Tuple[str, ...], Tuple[str, ...]]], Optional[str]]:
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
        return None, f'exceptions[{index}] missing required string field state'
    return (raw_path, owner, reason), None


def _require_non_empty_string(
    raw: dict,
    field: str,
    *,
    index: int,
) -> Tuple[Optional[str], Optional[str]]:
    value = raw.get(field)
    if not isinstance(value, str) or not value.strip():
        return None, f'exceptions[{index}] missing required string field: {field}'
    return value.strip(), None


def _normalize_exception_path(raw_path: str) -> str:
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
    if expires_on >= today:
        return None
    return f'exceptions[{index}] expired on {expires_on.isoformat()}: {normalized_path}'


def _validate_exception_rules(
    *,
    index: int,
    rules: Tuple[str, ...],
) -> Optional[str]:
    unknown_rules = sorted(rule for rule in rules if rule not in _KNOWN_RULE_CODES)
    if not unknown_rules:
        return None
    return 'exceptions[{}] unknown rule code(s): {}'.format(
        index,
        ', '.join(unknown_rules),
    )


def _unique_values(values: Tuple[str, ...]) -> Tuple[str, ...]:
    return tuple(dict.fromkeys(values))

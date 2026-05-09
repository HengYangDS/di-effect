"""Format exception registry helpers.

Responsibility: parse and validate optional format-exception metadata against policy state.
Usage: import from compliance checks and policy reports.
Boundary: read-only filesystem access plus registry validation only.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping as MappingABC
from datetime import date
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_compat.stdlib.datetime import date_fromisoformat
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_stdlib.runtime.time import utc_today
from di_effect_tooling.repo.paths.strings import normalize_rel_path as normalize_rel_path_source

from . import state

# ============================================================================
# Types and Constants
# ============================================================================

FORMAT_EXCEPTION_REGISTRY_PATH = Path('.config/tooling/repo/format_exceptions.toml')
_REQUIRED_FIELDS = ('path', 'format', 'owner', 'reason', 'expires_on')
_TXT_FORMAT = 'txt'

# ============================================================================
# Public API
# ============================================================================


def build_format_exception_report(
    root: Path,
    *,
    today: Optional[date] = None,
    policy_txt_files: Optional[Sequence[str]] = None,
) -> Dict[str, object]:
    """Build a validation report for format exception metadata."""
    current_day = today or utc_today()
    policy_txt = set(state.TXT_ALLOWED_FILES if policy_txt_files is None else policy_txt_files)
    registry_path = root / FORMAT_EXCEPTION_REGISTRY_PATH
    issues: List[str] = []
    entries: List[Dict[str, str]] = []
    expired: List[Dict[str, str]] = []

    if not registry_path.exists():
        if policy_txt:
            issues.append(
                f'Missing format exception registry: {FORMAT_EXCEPTION_REGISTRY_PATH.as_posix()}'
            )
        return _format_exception_report_payload(entries, expired, issues)

    raw_entries = _load_raw_registry_entries(registry_path, issues)
    if raw_entries is None:
        return _format_exception_report_payload(entries, expired, issues)

    _collect_registry_entries(
        raw_entries,
        entries=entries,
        expired=expired,
        issues=issues,
        today=current_day,
    )
    _collect_txt_alignment_issues(entries, policy_txt=policy_txt, issues=issues)
    return _format_exception_report_payload(entries, expired, issues)


# ============================================================================
# Private Helpers
# ============================================================================


def _is_expired(expiry: str, *, today: date) -> bool:
    return date_fromisoformat(expiry) < today


def _format_exception_report_payload(
    entries: Sequence[Dict[str, str]],
    expired: Sequence[Dict[str, str]],
    issues: Sequence[str],
) -> Dict[str, object]:
    return {
        'path': FORMAT_EXCEPTION_REGISTRY_PATH.as_posix(),
        'entries': list(entries),
        'expired': list(expired),
        'issues': list(issues),
    }


def _load_raw_registry_entries(
    registry_path: Path,
    issues: List[str],
) -> Optional[List[Dict[str, object]]]:
    try:
        payload = load_toml_mapping(registry_path, encoding='utf-8')
    except (OSError, TypeError, UnicodeDecodeError, ValueError) as exc:  # pragma: no cover
        issues.append(
            f'Failed to parse format exception registry '
            f'{FORMAT_EXCEPTION_REGISTRY_PATH.as_posix()}: {exc}'
        )
        return None
    raw_entries = payload.get('exceptions') if isinstance(payload, dict) else None
    if isinstance(raw_entries, list):
        entries: List[Dict[str, object]] = []
        for idx, entry in enumerate(raw_entries, start=1):
            if not isinstance(entry, MappingABC):
                issues.append(f'Invalid exception entry #{idx}: expected table.')
                continue
            entries.append(_string_key_mapping(entry))
        return entries
    issues.append(
        f'Format exception registry must define [[exceptions]] entries: '
        f'{FORMAT_EXCEPTION_REGISTRY_PATH.as_posix()}'
    )
    return []


def _collect_registry_entries(
    raw_entries: Sequence[Dict[str, object]],
    *,
    entries: List[Dict[str, str]],
    expired: List[Dict[str, str]],
    issues: List[str],
    today: date,
) -> None:
    seen_paths = set()
    for idx, raw in enumerate(raw_entries, start=1):
        entry = _normalize_registry_entry(raw, idx=idx, seen_paths=seen_paths, issues=issues)
        if entry is None:
            continue
        entries.append(entry)
        if _is_expired(entry['expires_on'], today=today):
            expired.append(entry)


def _normalize_registry_entry(
    raw: Dict[str, object],
    *,
    idx: int,
    seen_paths: Set[str],
    issues: List[str],
) -> Optional[Dict[str, str]]:
    missing = [field for field in _REQUIRED_FIELDS if field not in raw]
    if missing:
        issues.append(f'Exception entry #{idx} missing field(s): {", ".join(sorted(missing))}')
        return None
    path, fmt, owner, reason, expiry = _normalize_registry_entry_fields(raw, idx=idx, issues=issues)
    if path is None:
        return None
    issue = _registry_entry_validation_issue(
        path=path,
        fmt=fmt,
        owner=owner,
        reason=reason,
        expiry=expiry,
        seen_paths=seen_paths,
        idx=idx,
    )
    if issue is not None:
        issues.append(issue)
        return None
    seen_paths.add(path)
    return {
        'path': path,
        'format': fmt,
        'owner': owner,
        'reason': reason,
        'expires_on': expiry,
    }


def _normalize_registry_entry_fields(
    raw: Dict[str, object],
    *,
    idx: int,
    issues: List[str],
) -> Tuple[Optional[str], str, str, str, str]:
    raw_path = raw['path']
    raw_format = raw['format']
    raw_owner = raw['owner']
    raw_reason = raw['reason']
    raw_expiry = raw['expires_on']
    if (
        not isinstance(raw_path, str)
        or not isinstance(raw_format, str)
        or not isinstance(raw_owner, str)
        or not isinstance(raw_reason, str)
        or not isinstance(raw_expiry, str)
    ):
        issues.append(f'Exception entry #{idx} must use string field values.')
        return None, '', '', '', ''
    return (
        normalize_rel_path_source(raw_path),
        raw_format.strip().lstrip('.').lower(),
        raw_owner.strip(),
        raw_reason.strip(),
        raw_expiry.strip(),
    )


def _string_key_mapping(value: object) -> Dict[str, object]:
    if not isinstance(value, MappingABC):
        return {}
    return {str(key): item for key, item in value.items()}


def _registry_entry_validation_issue(
    *,
    path: str,
    fmt: str,
    owner: str,
    reason: str,
    expiry: str,
    seen_paths: Set[str],
    idx: int,
) -> Optional[str]:
    if not path:
        return f'Exception entry #{idx} has empty path.'
    if path in seen_paths:
        return f'Duplicate exception path in registry: {path}'
    if not fmt:
        return f'Exception entry #{idx} has empty format for {path}.'
    ext = Path(path).suffix.lower().lstrip('.')
    if ext and ext != fmt:
        return f'Exception format mismatch for {path}: format={fmt}, extension=.{ext}'
    if not owner:
        return f'Exception entry #{idx} has empty owner for {path}.'
    if not reason:
        return f'Exception entry #{idx} has empty reason for {path}.'
    try:
        date_fromisoformat(expiry)
    except ValueError:
        return f'Exception entry #{idx} has invalid expires_on for {path}: {expiry}'
    return None


def _collect_txt_alignment_issues(
    entries: Sequence[Dict[str, str]],
    *,
    policy_txt: Set[str],
    issues: List[str],
) -> None:
    registry_txt = {entry['path'] for entry in entries if entry['format'] == _TXT_FORMAT}
    for path in sorted(policy_txt - registry_txt):
        issues.append(f'Missing txt exception metadata for policy exception path: {path}')
    for path in sorted(registry_txt - policy_txt):
        issues.append(f'Registry txt exception path is not in policy TXT_ALLOWED_FILES: {path}')

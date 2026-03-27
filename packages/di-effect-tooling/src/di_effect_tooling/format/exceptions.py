"""Optional format exception registry helpers.

Responsibility: Parse and validate optional format exception metadata.
Usage: Used by format policy checks and compliance reports.
Boundary: Read-only filesystem access.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_compat.datetime import date_fromisoformat
from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.format.policy import TXT_ALLOWED_FILES

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'FORMAT_EXCEPTION_REGISTRY_PATH',
    'build_format_exception_report',
]

# ============================================================================
# Types and Constants
# ============================================================================

FORMAT_EXCEPTION_REGISTRY_PATH = Path('.config/tooling/repo/format_exceptions.toml')
_REQUIRED_FIELDS = ('path', 'format', 'owner', 'reason', 'expires_on')
_TXT_FORMAT = 'txt'

# ============================================================================
# Public API
# ============================================================================


def build_format_exception_report(  # noqa: C901, PLR0912, PLR0915
    root: Path,
    *,
    today: Optional[date] = None,
    policy_txt_files: Sequence[str] = (),
) -> Dict[str, object]:
    """Build a validation report for format exception metadata.

    Args:
        root (Path): Repository root path.
        today (Optional[date]): Override current date for tests.
        policy_txt_files (Sequence[str]): Optional policy exception list override.

    Returns:
        Dict[str, object]: Validation report payload.
    """
    current_day = today or datetime.now(timezone.utc).date()
    policy_txt = set(policy_txt_files) if policy_txt_files else set(TXT_ALLOWED_FILES)
    registry_path = root / FORMAT_EXCEPTION_REGISTRY_PATH
    issues: List[str] = []
    entries: List[Dict[str, str]] = []
    expired: List[Dict[str, str]] = []
    seen_paths = set()

    if not registry_path.exists():
        if policy_txt:
            issues.append(
                'Missing format exception registry: {0}'.format(
                    FORMAT_EXCEPTION_REGISTRY_PATH.as_posix()
                )
            )
        return {
            'path': FORMAT_EXCEPTION_REGISTRY_PATH.as_posix(),
            'entries': entries,
            'expired': expired,
            'issues': issues,
        }

    try:
        payload = tomllib.loads(read_text(registry_path, encoding='utf-8', errors='replace'))
    except (OSError, tomllib.TOMLDecodeError) as exc:  # pragma: no cover - defensive guard
        issues.append(
            'Failed to parse format exception registry {0}: {1}'.format(
                FORMAT_EXCEPTION_REGISTRY_PATH.as_posix(),
                exc,
            )
        )
        return {
            'path': FORMAT_EXCEPTION_REGISTRY_PATH.as_posix(),
            'entries': entries,
            'expired': expired,
            'issues': issues,
        }

    raw_entries = (
        payload['exceptions'] if isinstance(payload, dict) and 'exceptions' in payload else None
    )
    if not isinstance(raw_entries, list):
        issues.append(
            'Format exception registry must define [[exceptions]] entries: {0}'.format(
                FORMAT_EXCEPTION_REGISTRY_PATH.as_posix()
            )
        )
        raw_entries = []

    for idx, raw in enumerate(raw_entries, start=1):
        if not isinstance(raw, dict):
            issues.append(f'Invalid exception entry #{idx}: expected table.')
            continue

        missing = [field for field in _REQUIRED_FIELDS if field not in raw]
        if missing:
            issues.append(
                'Exception entry #{0} missing field(s): {1}'.format(idx, ', '.join(sorted(missing)))
            )
            continue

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
            continue

        path = _normalize_rel_path(raw_path)
        fmt = raw_format.strip().lstrip('.').lower()
        owner = raw_owner.strip()
        reason = raw_reason.strip()
        expiry = raw_expiry.strip()

        if not path:
            issues.append(f'Exception entry #{idx} has empty path.')
            continue
        if path in seen_paths:
            issues.append(f'Duplicate exception path in registry: {path}')
            continue
        seen_paths.add(path)

        if not fmt:
            issues.append(f'Exception entry #{idx} has empty format for {path}.')
            continue
        ext = Path(path).suffix.lower().lstrip('.')
        if ext and ext != fmt:
            issues.append(
                'Exception format mismatch for {0}: format={1}, extension=.{2}'.format(
                    path, fmt, ext
                )
            )
            continue
        if not owner:
            issues.append(f'Exception entry #{idx} has empty owner for {path}.')
            continue
        if not reason:
            issues.append(f'Exception entry #{idx} has empty reason for {path}.')
            continue
        try:
            _parse_date(expiry)
        except ValueError:
            issues.append(f'Exception entry #{idx} has invalid expires_on for {path}: {expiry}')
            continue

        entry = {
            'path': path,
            'format': fmt,
            'owner': owner,
            'reason': reason,
            'expires_on': expiry,
        }
        entries.append(entry)
        if _is_expired(expiry, today=current_day):
            expired.append(entry)

    registry_txt = {entry['path'] for entry in entries if entry['format'] == _TXT_FORMAT}
    missing_registry = sorted(policy_txt - registry_txt)
    for path in missing_registry:
        issues.append(f'Missing txt exception metadata for policy exception path: {path}')

    unmanaged_registry = sorted(registry_txt - policy_txt)
    for path in unmanaged_registry:
        issues.append(f'Registry txt exception path is not in policy TXT_ALLOWED_FILES: {path}')

    return {
        'path': FORMAT_EXCEPTION_REGISTRY_PATH.as_posix(),
        'entries': entries,
        'expired': expired,
        'issues': issues,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_rel_path(value: str) -> str:
    """Normalize a relative path to POSIX form.

    Args:
        value (str): Raw path token.

    Returns:
        str: Normalized repository-relative POSIX path.
    """
    return value.replace('\\', '/').lstrip('./').strip()


def _parse_date(value: str) -> date:
    """Parse an ISO date string.

    Args:
        value (str): ISO date text.

    Returns:
        date: Parsed date object.
    """
    return date_fromisoformat(value)


def _is_expired(expiry: str, *, today: date) -> bool:
    """Return True when an expiry date is in the past.

    Args:
        expiry (str): ISO date string to evaluate.
        today (date): Comparison baseline date.

    Returns:
        bool: True when ``expiry`` is earlier than ``today``.
    """
    return _parse_date(expiry) < today

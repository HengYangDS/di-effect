"""Validate resource URIs referenced in repo files."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Iterable
from typing import List

from di_effect_cli.output import emit_line
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.resources.paths import DEFAULT_SQL_DIALECT
from di_effect_stdlib.resources.paths import SQL_RESOURCE_TYPE
from di_effect_stdlib.resources.registry import ResourceRegistry
from di_effect_stdlib.resources.resolver import parse_resource_uri
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

SCAN_SUFFIXES = (
    '.py',
    '.pyi',
    '.md',
    '.rst',
    '.toml',
    '.json',
    '.yml',
    '.yaml',
)

ALLOWED_TEST_ORGS = {'test', 'local'}

RESOURCE_URI_RE = re.compile(r'(?<![A-Za-z0-9+.-])(?:res|resource)://[^\s"\'`]+')
TRAILING_CHARS = '`\'")],.;:}>'
PLACEHOLDER_CHARS = '<>{}[]'

# ============================================================================
# Helpers
# ============================================================================


def _iter_scan_paths(root: Path) -> Iterable[Path]:
    """Yield repository paths that match the scan suffixes.

    Args:
        root: Repository root to scan.

    Returns:
        Iterable of matching file paths.
    """
    return iter_repo_paths_by_suffix(root, suffixes=SCAN_SUFFIXES)


def _strip_uri(value: str) -> str:
    """Strip whitespace and trailing punctuation from a URI token.

    Args:
        value: Raw URI token.

    Returns:
        Cleaned URI token.
    """
    cleaned = value.strip()
    return cleaned.rstrip(TRAILING_CHARS)


def _is_placeholder(value: str) -> bool:
    """Return True when the URI looks like a placeholder value.

    Args:
        value: Normalized URI token.

    Returns:
        True when the URI should be ignored during validation.
    """
    if value in {'res://', 'resource://'}:
        return True
    if any(char in value for char in PLACEHOLDER_CHARS):
        return True
    return '?' in value


def _normalize_scheme(value: str) -> str:
    """Normalize the resource URI scheme to res://.

    Args:
        value: Raw or normalized URI token.

    Returns:
        URI token with a standardized scheme.
    """
    if value.startswith('resource://'):
        return 'res://' + value[len('resource://') :]
    return value


def _canonicalize_uri(parsed) -> str:
    """Build a canonical resource URI string from parsed components.

    Args:
        parsed: Parsed resource URI value.

    Returns:
        Canonical resource URI string.
    """
    segments = [parsed.pack, parsed.type]
    if parsed.type == SQL_RESOURCE_TYPE:
        segments.append(parsed.dialect or DEFAULT_SQL_DIALECT)
    segments.append(parsed.scope)
    segments.extend(parsed.domain)
    segments.append(parsed.name)
    suffix = f'@{parsed.version}' if parsed.version else ''
    return f'res://{parsed.org}/' + '/'.join(segments) + suffix


def _iter_uris(line: str) -> Iterable[str]:
    """Yield resource URIs found in a single line of text.

    Args:
        line: Line to scan.

    Yields:
        Iterable[str]: URI tokens.
    """
    for match in RESOURCE_URI_RE.finditer(line):
        yield _strip_uri(match.group(0))


def _validate_uri(raw: str, rel: str, idx: int, known_uris: set) -> str:
    """Validate a resource URI and return an error message if invalid.

    Args:
        raw: Raw URI token from the source file.
        rel: Relative path to the source file.
        idx: Line number where the URI appears.
        known_uris: Set of known registry URIs.

    Returns:
        Error message, or an empty string when the URI is valid or ignored.
    """
    if not raw:
        return ''
    normalized = _normalize_scheme(raw)
    if _is_placeholder(normalized):
        return ''
    try:
        parsed = parse_resource_uri(normalized)
    except ValueError as exc:
        return f'{rel}:{idx} invalid resource uri "{raw}": {exc}'
    if parsed.org in ALLOWED_TEST_ORGS:
        return ''
    if not parsed.version:
        return f'{rel}:{idx} missing resource uri version: {raw}'
    canonical = _canonicalize_uri(parsed)
    if canonical not in known_uris:
        return f'{rel}:{idx} unknown resource uri: {raw}'
    return ''


def _scan_path(path: Path, root: Path, known_uris: set) -> List[str]:
    """Scan a file for resource URIs and collect validation errors.

    Args:
        path: File path to scan.
        root: Repository root used for relative paths.
        known_uris: Set of known registry URIs.

    Returns:
        List of validation error strings for the file.
    """
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        return []
    try:
        lines = read_text(path, encoding='utf-8-sig', errors='replace').splitlines()
    except OSError:
        return []
    errors: List[str] = []
    for idx, line in enumerate(lines, 1):
        for raw in _iter_uris(line):
            error = _validate_uri(raw, rel, idx, known_uris)
            if error:
                errors.append(error)
    return errors


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the resource URI validation check.

    Returns:
        Process exit code, where 0 is success.
    """
    root = repo_root()
    registry_path = root / 'resources' / 'registry' / 'resources.json'
    if not registry_path.exists():
        emit_line(f'Resource registry not found: {registry_path}')
        return 1

    registry = ResourceRegistry.load_json(str(registry_path))
    known_uris = {entry.uri for entry in registry.entries()}
    errors: List[str] = []

    for path in _iter_scan_paths(root):
        errors.extend(_scan_path(path, root, known_uris))

    if errors:
        emit_line('Resource URI validation errors:')
        for error in errors:
            emit_line(f'- {error}')
        return 1

    emit_line('Resource URI check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

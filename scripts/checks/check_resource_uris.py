"""Validate resource URIs referenced in repo files."""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.resources.paths import DEFAULT_SQL_DIALECT
from di_effect_stdlib.resources.paths import SQL_RESOURCE_TYPE
from di_effect_stdlib.resources.registry import ResourceRegistry
from di_effect_stdlib.resources.resolver import parse_resource_uri
from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.resource_rules_policy import RESOURCE_URI_ALLOWED_TEST_ORGS
from di_effect_tooling.repo.resource_rules_policy import RESOURCE_URI_REGISTRY_PATH
from di_effect_tooling.repo.resource_rules_policy import RESOURCE_URI_SCAN_SUFFIXES
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
ALLOWED_TEST_ORGS = set(RESOURCE_URI_ALLOWED_TEST_ORGS)

RESOURCE_URI_RE = re.compile(r'(?<![A-Za-z0-9+.-])(?:res|resource)://[^\s"\'`]+')
TRAILING_CHARS = '`\'")],.;:}>'
PLACEHOLDER_CHARS = '<>{}[]'
RESOURCE_URI_SIGNAL_HINTS = ('res://', 'resource://')
RESOURCE_URI_SIGNAL_BYTES = tuple(hint.encode('ascii') for hint in RESOURCE_URI_SIGNAL_HINTS)

# ============================================================================
# CLI
# ============================================================================

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Optional files or directories to scan instead of the default repo scope.',
)

app = typer.Typer(help='Validate resource URIs referenced in repo files.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: Optional[List[Path]] = PATHS_ARGUMENT,
) -> int:
    """Run the resource URI validation check.

    Returns:
        Process exit code, where 0 is success.
    """
    args = SimpleNamespace(paths=paths)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = repo_root()
    registry_path = root / RESOURCE_URI_REGISTRY_PATH
    if not registry_path.exists():
        emit_check_error(
            'Resource URI',
            reason='resource registry not found: {0}'.format(RESOURCE_URI_REGISTRY_PATH.as_posix()),
        )
        return 1

    registry = ResourceRegistry.load_json(str(registry_path))
    known_uris = {entry.uri for entry in registry.entries()}
    errors: List[str] = []
    targets = _resolve_scan_targets(root, args.paths)

    for path in _iter_scan_paths(root, targets):
        errors.extend(_scan_path(path, root, known_uris))

    if errors:
        emit_check_failure_report(
            'Resource URI',
            issues=errors,
            hint='use versioned canonical resource URIs declared in resources/registry/resources.json',
            issue_title='Validation issues',
        )
        return 1

    emit_check_success('Resource URI')
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _iter_scan_paths(root: Path, targets: Optional[Sequence[Path]] = None) -> Iterable[Path]:
    """Yield repository paths that match the scan suffixes."""
    if not targets:
        candidates = iter_repo_paths_by_suffix(root, suffixes=RESOURCE_URI_SCAN_SUFFIXES)
        return sorted(candidates, key=lambda path: path.as_posix())
    suffixes = tuple(str(item).lower() for item in RESOURCE_URI_SCAN_SUFFIXES)
    files = []
    seen = set()
    for target in targets:
        if not target.exists():
            continue
        if target.is_file():
            if not target.as_posix().lower().endswith(suffixes):
                continue
            resolved = target.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            files.append(target)
            continue
        for path in iter_repo_paths_by_suffix(
            root, paths=[target], suffixes=RESOURCE_URI_SCAN_SUFFIXES
        ):
            resolved = path.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            files.append(path)
    return sorted(files, key=lambda path: path.as_posix())


def _strip_uri(value: str) -> str:
    """Strip whitespace and trailing punctuation from a URI token."""
    cleaned = value.strip()
    return cleaned.rstrip(TRAILING_CHARS)


def _is_placeholder(value: str) -> bool:
    """Return True when the URI looks like a placeholder value."""
    if value in {'res://', 'resource://'}:
        return True
    if any(char in value for char in PLACEHOLDER_CHARS):
        return True
    return '?' in value


def _normalize_scheme(value: str) -> str:
    """Normalize the resource URI scheme to res://."""
    if value.startswith('resource://'):
        return 'res://' + value[len('resource://') :]
    return value


def _canonicalize_uri(parsed) -> str:
    """Build a canonical resource URI string from parsed components."""
    segments = [parsed.pack, parsed.type]
    if parsed.type == SQL_RESOURCE_TYPE:
        segments.append(parsed.dialect or DEFAULT_SQL_DIALECT)
    segments.append(parsed.scope)
    segments.extend(parsed.domain)
    segments.append(parsed.name)
    suffix = f'@{parsed.version}' if parsed.version else ''
    return f'res://{parsed.org}/' + '/'.join(segments) + suffix


def _iter_uris(line: str) -> Iterable[str]:
    """Yield resource URIs found in a single line of text."""
    for match in RESOURCE_URI_RE.finditer(line):
        yield _strip_uri(match.group(0))


def _validate_uri(raw: str, rel: str, idx: int, known_uris: set) -> str:
    """Validate a resource URI and return an error message if invalid."""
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
    """Scan a file for resource URIs and collect validation errors."""
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        return []
    text = _read_text_if_resource_uri_candidate(path)
    if text is None:
        return []
    lines = text.splitlines()
    errors: List[str] = []
    for idx, line in enumerate(lines, 1):
        for raw in _iter_uris(line):
            error = _validate_uri(raw, rel, idx, known_uris)
            if error:
                errors.append(error)
    return errors


def _read_text_if_resource_uri_candidate(path: Path) -> Optional[str]:
    """Return decoded text only when file bytes contain one URI signal hint."""
    try:
        payload = path.read_bytes()
    except OSError:
        return None
    if not any(hint in payload for hint in RESOURCE_URI_SIGNAL_BYTES):
        return None
    try:
        return payload.decode('utf-8-sig')
    except UnicodeDecodeError:
        return payload.decode('utf-8', errors='replace')


def _resolve_scan_targets(root: Path, requested_paths: Optional[Sequence[Path]]) -> List[Path]:
    """Resolve optional scoped targets for resource URI checks."""
    if not requested_paths:
        return []
    targets = []
    seen = set()
    for raw in requested_paths:
        candidate = (root / raw).resolve()
        if not candidate.exists():
            continue
        resolved = candidate.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        targets.append(candidate)
    return targets


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    if argv is not None:
        sys.argv = [sys.argv[0], *list(argv)]
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

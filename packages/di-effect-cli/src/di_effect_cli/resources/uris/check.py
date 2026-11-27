"""Resource URI validation check.

Responsibility: validate resource URI references against the tracked resource registry.
Usage: call from resource URI CLI surfaces and focused tests.
Boundary: resource URI check only; registry generation and pack mutation live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Iterable
from collections.abc import Sequence
from pathlib import Path

from di_effect_cli.resources.governance import UriRules
from di_effect_cli.resources.governance import load_resource_rules
from di_effect_cli.resources.reporting import emit_check_error
from di_effect_cli.resources.reporting import emit_issue_check_outcome
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.resources.index import ResourceRegistry
from di_effect_stdlib.resources.model.uri import ResourceUri
from di_effect_stdlib.resources.paths import DEFAULT_SQL_DIALECT
from di_effect_stdlib.resources.paths import SQL_RESOURCE_TYPE
from di_effect_stdlib.resources.resolver import parse_resource_uri

# ============================================================================
# Types and Constants
# ============================================================================

_PLACEHOLDER_CHARS = "<>{}[]"
_RESOURCE_URI_RE = re.compile(r'(?<![A-Za-z0-9+.-])(?:res|resource)://[^\s"\'`]+')
_RESOURCE_URI_SIGNAL_BYTES = tuple(hint.encode("ascii") for hint in ("res://", "resource://"))
_TRAILING_CHARS = "`'\")],.;:}>"

# ============================================================================
# Public API
# ============================================================================


def iter_uris(line: str) -> Iterable[str]:
    """Yield resource URIs found in a single line of text."""
    for match in _RESOURCE_URI_RE.finditer(line):
        yield match.group(0).strip().rstrip(_TRAILING_CHARS)


def collect_uri_scan_errors(
    root: Path,
    known_uris: set,
    targets: Sequence[Path] | None = None,
    *,
    rules: UriRules,
) -> list[str]:
    """Collect resource URI validation errors from scan targets under one root."""
    errors: list[str] = []
    for path in _iter_scan_paths(root, targets, rules.scan_suffixes):
        errors.extend(_scan_path(path, root, known_uris, rules))
    return errors


def run_resource_uri_check(root: Path, paths: Sequence[Path] = ()) -> int:
    """Check the resource URIs under one root against its registry and rules."""
    try:
        rules = load_resource_rules(root).uris
    except ValueError as exc:
        emit_check_error("Resource URI", reason=str(exc))
        return 1
    registry_path = root / rules.registry_path
    if not registry_path.exists():
        emit_check_error(
            "Resource URI",
            reason=f"resource registry not found: {rules.registry_path.as_posix()}",
        )
        return 1

    registry = ResourceRegistry.load_json(str(registry_path))
    known_uris = {entry.uri for entry in registry.entries()}
    errors = collect_uri_scan_errors(
        root, known_uris, _resolve_scan_targets(root, paths), rules=rules
    )
    return emit_issue_check_outcome(
        "Resource URI",
        issues=errors,
        hint="use versioned canonical resource URIs declared in resources/registry/resources.json",
        issue_title="Validation issues",
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_scan_targets(root: Path, requested_paths: Sequence[Path]) -> list[Path]:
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


def _iter_scan_paths(
    root: Path,
    targets: Sequence[Path] | None,
    scan_suffixes: tuple[str, ...],
) -> Iterable[Path]:
    """Return the files to scan: the whole root, or the supported files under the targets."""
    if not targets:
        candidates = iter_repo_paths_by_suffix(root, suffixes=scan_suffixes)
        return sorted(candidates, key=lambda path: path.as_posix())
    suffixes = tuple(str(item).lower() for item in scan_suffixes)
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
            root,
            paths=[target],
            suffixes=scan_suffixes,
        ):
            resolved = path.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            files.append(path)
    return sorted(files, key=lambda path: path.as_posix())


def _scan_path(path: Path, root: Path, known_uris: set, rules: UriRules) -> list[str]:
    """Return the resource URI errors of one file."""
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        return []
    try:
        text = _read_text_if_resource_uri_candidate(path)
    except OSError as exc:
        return [f"{rel}: cannot read resource URI input: {exc}"]
    if text is None:
        return []
    errors: list[str] = []
    for line_number, line in enumerate(text.splitlines(), 1):
        for raw in iter_uris(line):
            error = _validate_resource_uri(raw, f"{rel}:{line_number}", known_uris, rules)
            if error:
                errors.append(error)
    return errors


def _read_text_if_resource_uri_candidate(path: Path) -> str | None:
    payload = path.read_bytes()
    if not any(hint in payload for hint in _RESOURCE_URI_SIGNAL_BYTES):
        return None
    try:
        return payload.decode("utf-8")
    except UnicodeDecodeError:
        return payload.decode("utf-8", errors="replace")


def _validate_resource_uri(raw: str, where: str, known_uris: set, rules: UriRules) -> str:
    """Return the error of one resource URI reference, or an empty string."""
    if not raw:
        return ""
    normalized = _normalize_scheme(raw)
    if _is_placeholder(normalized):
        return ""
    try:
        parsed = parse_resource_uri(normalized)
    except ValueError as exc:
        return f'{where} invalid resource uri "{raw}": {exc}'
    if parsed.org in rules.allowed_test_orgs:
        return ""
    if not parsed.version:
        return f"{where} missing resource uri version: {raw}"
    return (
        f"{where} unknown resource uri: {raw}"
        if _canonicalize_uri(parsed) not in known_uris
        else ""
    )


def _normalize_scheme(value: str) -> str:
    if value.startswith("resource://"):
        return "res://" + value[len("resource://") :]
    return value


def _is_placeholder(value: str) -> bool:
    if value in {"res://", "resource://"}:
        return True
    if any(char in value for char in _PLACEHOLDER_CHARS):
        return True
    return "?" in value


def _canonicalize_uri(parsed: ResourceUri) -> str:
    segments = [parsed.pack, parsed.type]
    if parsed.type == SQL_RESOURCE_TYPE:
        segments.append(parsed.dialect or DEFAULT_SQL_DIALECT)
    segments.append(parsed.scope)
    segments.extend(parsed.domain)
    segments.append(parsed.name)
    suffix = f"@{parsed.version}" if parsed.version else ""
    return f"res://{parsed.org}/" + "/".join(segments) + suffix

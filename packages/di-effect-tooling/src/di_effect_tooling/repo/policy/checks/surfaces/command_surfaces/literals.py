"""Command literal inspection helpers.

Responsibility: resolve governed command-literal policy scope and collect violations.
Usage: import from package-owned CLI surfaces or focused runtime tests.
Boundary: repository inspection logic only; no CLI bootstrap or terminal report emission.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Iterable
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path

import di_effect_tooling.repo.policy.checks.command_surfaces.command_literals as command_literals_policy
from di_effect_core.runtime.fingerprints.content import digest_tokens
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text_lines
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.repo.paths.resolution import resolve_repo_input_path
from di_effect_tooling.repo.policy.checks.command_surfaces.command_literals import (
    COMMAND_LITERALS_ALLOWED_PATHS,
)
from di_effect_tooling.repo.policy.checks.command_surfaces.command_literals import (
    COMMAND_LITERALS_ALLOWED_PREBUILT_PREFIXES,
)
from di_effect_tooling.repo.policy.checks.command_surfaces.command_literals import (
    COMMAND_LITERALS_COMMAND_PLANE_DERIVED_TEXT_PATTERNS,
)
from di_effect_tooling.repo.policy.checks.command_surfaces.command_literals import (
    COMMAND_LITERALS_COMMAND_PLANE_DERIVED_TEXT_VALIDATED_PATHS,
)
from di_effect_tooling.repo.policy.checks.command_surfaces.command_literals import (
    COMMAND_LITERALS_COMMAND_PLANE_ENTRYPOINT,
)
from di_effect_tooling.repo.policy.checks.command_surfaces.command_literals import (
    COMMAND_LITERALS_COMMAND_PLANE_NONCANONICAL_PATTERNS,
)
from di_effect_tooling.repo.policy.checks.command_surfaces.command_literals import (
    COMMAND_LITERALS_COMMAND_PLANE_NONCANONICAL_VALIDATED_PATHS,
)
from di_effect_tooling.repo.policy.checks.command_surfaces.command_literals import (
    COMMAND_LITERALS_COMMAND_PLANE_VALIDATED_PATHS,
)
from di_effect_tooling.repo.policy.checks.command_surfaces.command_literals import (
    COMMAND_LITERALS_KEY_PATTERNS,
)
from di_effect_tooling.repo.policy.checks.command_surfaces.command_literals import (
    COMMAND_LITERALS_PATH_PATTERNS,
)
from di_effect_tooling.repo.policy.checks.command_surfaces.command_literals import (
    COMMAND_LITERALS_SCAN_EXACT_PATHS,
)
from di_effect_tooling.repo.policy.checks.command_surfaces.command_literals import (
    COMMAND_LITERALS_SCAN_SUFFIXES,
)
from di_effect_tooling.repo.policy.checks.results import ScopedIssueResult
from di_effect_tooling.repo.policy.contracts.fingerprint import (
    compute_repo_path_content_fingerprint,
)
from di_effect_tooling.repo.runtime.changed_scope.repo_state import RepoStateScope
from di_effect_tooling.repo.runtime.command_plane_registry.catalog import (
    iter_command_plane_group_specs,
)
from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    iter_cli_command_plane_registry_payload_paths,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_prefix,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.text import (
    extract_di_effect_command_tokens,
)

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Command literals'
CHECK_HINT = (
    'use resource.uri (res://) for literal paths and keep di-effect commands registered on the '
    'command plane'
)
CACHE_ENV = 'DI_EFFECT_COMMAND_LITERALS_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_COMMAND_LITERALS_CACHE_PATH'
CACHE_VERSION = 1
CACHE_KEY = 'command_literals.full'
DEFAULT_CACHE_PATH = Path('var/cache/repo/command_literals.json')
RUNTIME_ARTIFACT_PREFIX = 'var/'
SUPPORTED_SUFFIXES = COMMAND_LITERALS_SCAN_SUFFIXES
SUPPORTED_SUFFIX_SET = frozenset(suffix.lower() for suffix in SUPPORTED_SUFFIXES)
SCAN_EXACT_PATHS = frozenset(COMMAND_LITERALS_SCAN_EXACT_PATHS)
ALLOWED_PATHS = frozenset(COMMAND_LITERALS_ALLOWED_PATHS)
PATTERNS = COMMAND_LITERALS_KEY_PATTERNS + COMMAND_LITERALS_PATH_PATTERNS
COMMAND_PLANE_ENTRYPOINT = str(COMMAND_LITERALS_COMMAND_PLANE_ENTRYPOINT)
ALLOWED_PREBUILT_PREFIXES = tuple(COMMAND_LITERALS_ALLOWED_PREBUILT_PREFIXES)
COMMAND_PLANE_VALIDATED_PATHS = tuple(COMMAND_LITERALS_COMMAND_PLANE_VALIDATED_PATHS)
COMMAND_PLANE_NONCANONICAL_VALIDATED_PATHS = tuple(
    COMMAND_LITERALS_COMMAND_PLANE_NONCANONICAL_VALIDATED_PATHS
)
COMMAND_PLANE_NONCANONICAL_PATTERNS = tuple(COMMAND_LITERALS_COMMAND_PLANE_NONCANONICAL_PATTERNS)
COMMAND_PLANE_DERIVED_TEXT_VALIDATED_PATHS = tuple(
    COMMAND_LITERALS_COMMAND_PLANE_DERIVED_TEXT_VALIDATED_PATHS
)
COMMAND_PLANE_DERIVED_TEXT_PATTERNS = tuple(COMMAND_LITERALS_COMMAND_PLANE_DERIVED_TEXT_PATTERNS)
_DIEFFECT_COMMAND_RE = re.compile(
    r'(?<![\w.-])' + re.escape(COMMAND_PLANE_ENTRYPOINT) + r'(?:\s+[^\s`|,;)]*){0,16}'
)
_DIEFFECT_ARGV_RE = re.compile(
    r'(?P<argv>[\'"]'
    + re.escape(COMMAND_PLANE_ENTRYPOINT)
    + r'[\'"](?:\s*,\s*[\'"][^\'"]+[\'"]){1,16})'
)
_QUOTED_ARG_RE = re.compile(r'[\'"]([^\'"]+)[\'"]')
_KNOWN_DIEFFECT_ROOTS = frozenset(
    next(iter(group.path)) for group in iter_command_plane_group_specs() if group.path
) | frozenset(prefix[0] for prefix in ALLOWED_PREBUILT_PREFIXES if prefix)
_KNOWN_DIEFFECT_GROUP_PATHS = frozenset(
    tuple(group.path) for group in iter_command_plane_group_specs() if group.path
)
_PATH_FRAGMENT = 'path'
_FORWARD_SEPARATOR = '/'
_BACKWARD_SEPARATOR = '\\'
_COMMAND_FRAGMENT = 'command'
_COMMAND_TEXT_FRAGMENT = f'{_COMMAND_FRAGMENT}_text'
_GENERAL_LITERAL_TRIGGER_TOKENS = (
    f'sql.{_PATH_FRAGMENT}',
    f'ddb.script.{_PATH_FRAGMENT}',
    f'sql{_FORWARD_SEPARATOR}',
    f'sql{_BACKWARD_SEPARATOR}',
    f'ddb{_FORWARD_SEPARATOR}',
    f'ddb{_BACKWARD_SEPARATOR}',
)
_NONCANONICAL_COMMAND_TRIGGER_TOKENS = (
    'python',
    'tox',
    '<repo-module>',
    'gitlab-first',
    COMMAND_PLANE_ENTRYPOINT,
)
_DERIVED_COMMAND_TRIGGER_TOKENS = (
    COMMAND_PLANE_ENTRYPOINT,
    f'build_public_tool_{_COMMAND_TEXT_FRAGMENT}',
    f'build_di_effect_{_COMMAND_TEXT_FRAGMENT}',
    f'build_di_effect_{_COMMAND_FRAGMENT}',
)

# ============================================================================
# Public API
# ============================================================================


def collect_command_literal_check_result(
    root: Path,
    *,
    explicit_paths: Sequence[str] | None,
    changed_only: bool,
    base: str | None,
    head: str | None,
) -> ScopedIssueResult:
    """Collect one full command-literal check result."""
    scope_paths, scope_notice = resolve_command_literal_scope_paths(
        root,
        explicit_paths=explicit_paths,
        changed_only=changed_only,
        base=base,
        head=head,
    )
    issues: list[str] = []
    force_command_plane = bool(explicit_paths)
    for path in scope_paths:
        if _is_allowed(path, root):
            continue
        issues.extend(
            _collect_path_issues(
                path,
                root,
                force_command_plane=force_command_plane,
            )
        )
    return ScopedIssueResult(
        scope_paths=scope_paths,
        issues=tuple(issues),
        scope_notice=scope_notice,
    )


def resolve_command_literal_scope_paths(
    root: Path,
    *,
    explicit_paths: Sequence[str] | None,
    changed_only: bool,
    base: str | None,
    head: str | None,
) -> tuple[tuple[Path, ...], str | None]:
    """Resolve governed paths from explicit args, diff scope, or the full policy scope."""
    if explicit_paths:
        candidates = [resolve_repo_input_path(root, raw) for raw in explicit_paths]
        return _filter_scope_paths(candidates, root=root), None
    if not changed_only:
        return tuple(_iter_scope_paths(root)), None

    changed = git_changed_files(
        root,
        base,
        head,
        include_untracked=False,
    )
    if changed is None:
        return (
            tuple(_iter_scope_paths(root)),
            'unable to resolve git changed files; falling back to full policy scope',
        )
    candidates = [resolve_repo_input_path(root, rel) for rel in changed]
    return _filter_scope_paths(candidates, root=root), None


def compute_command_literal_fingerprint(
    root: Path,
    *,
    explicit_paths: Sequence[str] | None = None,
    changed_only: bool = False,
    base: str | None = None,
    head: str | None = None,
) -> str | None:
    """Compute the full-scope command-literal cache fingerprint."""
    if explicit_paths or changed_only or base or head:
        return None
    scope_paths, _scope_notice = resolve_command_literal_scope_paths(
        root,
        explicit_paths=None,
        changed_only=False,
        base=None,
        head=None,
    )
    input_paths = _command_literal_fingerprint_paths(root, scope_paths)
    scope_fingerprint = compute_repo_path_content_fingerprint(root, input_paths)
    if not scope_fingerprint:
        return None
    return digest_tokens(('command_literals', str(CACHE_VERSION), scope_fingerprint))


def compute_command_literal_repo_state(
    root: Path,
    *,
    env: Mapping[str, str] | None = None,
) -> dict | None:
    """Return a cheap repo-state summary for full command-literal cache hits."""
    return command_literal_repo_state_scope(root).compute(root, env=env)


def command_literal_repo_state_scope(root: Path) -> RepoStateScope:
    """Return the command-literal repo-state scope."""
    return RepoStateScope(
        path_globs=_command_literal_repo_state_globs(),
        exclude_globs=(RUNTIME_ARTIFACT_PREFIX + '**',),
        static_paths=_command_literal_repo_state_static_paths(root),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_scope_paths(root: Path) -> Iterable[Path]:
    paths = list(iter_repo_paths_by_suffix(root, suffixes=SUPPORTED_SUFFIXES))
    paths.extend(root / rel for rel in sorted(SCAN_EXACT_PATHS))
    return tuple(path for path in paths if path.is_file() and _is_supported_scan_path(path, root))


def _command_literal_fingerprint_paths(root: Path, scope_paths: Sequence[Path]) -> tuple[Path, ...]:
    paths: list[Path] = []
    seen: set[Path] = set()

    def _add(path: Path) -> None:
        try:
            resolved = path.resolve()
        except OSError:
            resolved = path
        if resolved in seen or not resolved.is_file():
            return
        seen.add(resolved)
        paths.append(resolved)

    for path in scope_paths:
        _add(path)
    _add(root / command_literals_policy.COMMAND_LITERALS_POLICY_PATH)
    module_file = getattr(command_literals_policy, '__file__', None)
    if module_file:
        _add(Path(str(module_file)))
    for path in iter_cli_command_plane_registry_payload_paths():
        _add(path)
    return tuple(sorted(paths))


def _command_literal_repo_state_globs() -> tuple[str, ...]:
    return tuple(f'**/*{suffix}' for suffix in SUPPORTED_SUFFIXES)


def _command_literal_repo_state_static_paths(root: Path) -> tuple[Path, ...]:
    paths: list[Path] = [root / rel for rel in sorted(SCAN_EXACT_PATHS)]
    paths.append(root / command_literals_policy.COMMAND_LITERALS_POLICY_PATH)
    module_file = getattr(command_literals_policy, '__file__', None)
    if module_file:
        paths.append(Path(str(module_file)))
    paths.extend(iter_cli_command_plane_registry_payload_paths())
    return tuple(sorted({path.resolve() for path in paths}, key=lambda item: item.as_posix()))


def _filter_scope_paths(candidates: Sequence[Path | None], *, root: Path) -> tuple[Path, ...]:
    resolved: list[Path] = []
    seen = set()
    for candidate in candidates:
        if candidate is None:
            continue
        if candidate in seen:
            continue
        seen.add(candidate)
        if not candidate.is_file():
            continue
        if not _is_supported_scan_path(candidate, root):
            continue
        resolved.append(candidate)
    return tuple(resolved)


def _is_supported_scan_path(path: Path, root: Path) -> bool:
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        return False
    if rel.startswith(RUNTIME_ARTIFACT_PREFIX):
        return False
    if path.suffix.lower() in SUPPORTED_SUFFIX_SET:
        return True
    return rel in SCAN_EXACT_PATHS


def _is_allowed(path: Path, root: Path) -> bool:
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        return False
    return rel in ALLOWED_PATHS


def _collect_path_issues(
    path: Path,
    root: Path,
    *,
    force_command_plane: bool = False,
) -> list[str]:
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        return []
    if rel in ALLOWED_PATHS:
        return []
    try:
        text, lines = read_text_lines(path, encoding='utf-8')
    except OSError:
        return []
    if not _content_may_contain_issue(rel, text, force_command_plane=force_command_plane):
        return []
    issues: list[str] = []
    for idx, line in enumerate(lines, start=1):
        issues.extend(
            _collect_line_issues(
                rel,
                idx,
                line,
                force_command_plane=force_command_plane,
            )
        )
    return issues


def _collect_line_issues(
    rel: str,
    line_number: int,
    line: str,
    *,
    force_command_plane: bool,
) -> list[str]:
    issues: list[str] = []
    for label, pattern in PATTERNS:
        if pattern.search(line):
            issues.append(f"{rel}:{line_number} contains hard-coded '{label}'")
    if force_command_plane or _is_noncanonical_command_plane_validated_path(rel):
        issues.extend(_collect_noncanonical_command_plane_issues(rel, line_number, line))
    if _is_derived_text_validated_path(rel):
        issues.extend(_collect_derived_command_text_issues(rel, line_number, line))
    if (force_command_plane or _is_command_plane_validated_path(rel)) and not (
        _is_derived_text_validated_path(rel) and _has_command_argv_entrypoint_literal(line)
    ):
        issues.extend(_collect_dieffect_command_issues(rel, line_number, line))
    return issues


def _content_may_contain_issue(
    rel: str,
    text: str,
    *,
    force_command_plane: bool,
) -> bool:
    if _contains_any(text, _GENERAL_LITERAL_TRIGGER_TOKENS):
        return True
    if (force_command_plane or _is_noncanonical_command_plane_validated_path(rel)) and (
        _contains_any(text, _NONCANONICAL_COMMAND_TRIGGER_TOKENS)
    ):
        return True
    if _is_derived_text_validated_path(rel) and _contains_any(
        text,
        _DERIVED_COMMAND_TRIGGER_TOKENS,
    ):
        return True
    return (force_command_plane or _is_command_plane_validated_path(rel)) and (
        COMMAND_PLANE_ENTRYPOINT in text
    )


def _contains_any(text: str, tokens: tuple[str, ...]) -> bool:
    return any(token in text for token in tokens)


def _collect_noncanonical_command_plane_issues(
    rel: str,
    line_number: int,
    line: str,
) -> list[str]:
    issues = []
    for label, pattern, guidance in COMMAND_PLANE_NONCANONICAL_PATTERNS:
        if not pattern.search(line):
            continue
        issues.append(
            f"{rel}:{line_number} contains noncanonical command-plane entrypoint '{label}': {guidance}"
        )
    return issues


def _collect_derived_command_text_issues(
    rel: str,
    line_number: int,
    line: str,
) -> list[str]:
    issues = []
    for label, pattern, guidance in COMMAND_PLANE_DERIVED_TEXT_PATTERNS:
        if not pattern.search(line):
            continue
        issues.append(
            f"{rel}:{line_number} contains hard-coded command-plane literal '{label}': {guidance}"
        )
    return issues


def _has_command_argv_entrypoint_literal(line: str) -> bool:
    for label, pattern, _guidance in COMMAND_PLANE_DERIVED_TEXT_PATTERNS:
        if label == 'command argv entrypoint literal' and pattern.search(line):
            return True
    return False


def _collect_dieffect_command_issues(rel: str, line_number: int, line: str) -> list[str]:
    issues = []
    seen = set()
    for tokens in _iter_dieffect_command_tokens(line):
        if tokens in seen:
            continue
        seen.add(tokens)
        command_path = tokens[1:]
        if not _should_validate_dieffect_command_path(command_path):
            continue
        if _dieffect_command_resolves(command_path):
            continue
        issues.append(
            "{}:{} contains unregistered di-effect command '{}'".format(
                rel,
                line_number,
                ' '.join(tokens),
            )
        )
    return issues


def _iter_dieffect_command_tokens(line: str) -> Iterable[tuple[str, ...]]:
    yield from _iter_dieffect_command_argv_tokens(line)
    for match in _DIEFFECT_COMMAND_RE.finditer(line):
        raw = match.group(0).strip()
        if not raw:
            continue
        tokens = extract_di_effect_command_tokens(raw)
        normalized = tuple(_normalize_command_token(token) for token in tokens if token)
        if normalized:
            yield normalized


def _iter_dieffect_command_argv_tokens(line: str) -> Iterable[tuple[str, ...]]:
    for match in _DIEFFECT_ARGV_RE.finditer(line):
        raw = match.group('argv')
        tokens = tuple(_normalize_command_token(token) for token in _QUOTED_ARG_RE.findall(raw))
        normalized = tuple(token for token in tokens if token)
        if normalized:
            yield normalized


def _normalize_command_token(token: str) -> str:
    return token.strip().strip('`\'"').rstrip('.:')


def _should_validate_dieffect_command_path(command_path: Sequence[str]) -> bool:
    if not command_path:
        return False
    first = str(command_path[0] or '').strip()
    if not first:
        return False
    return first in _KNOWN_DIEFFECT_ROOTS


def _dieffect_command_resolves(command_path: Sequence[str]) -> bool:
    normalized = tuple(str(token or '').strip() for token in command_path if str(token).strip())
    if not normalized:
        return False
    if any(
        normalized[: len(prefix)] == tuple(prefix) for prefix in ALLOWED_PREBUILT_PREFIXES if prefix
    ):
        return True
    if normalized in _KNOWN_DIEFFECT_GROUP_PATHS:
        return True
    return resolve_command_plane_command_spec_prefix(normalized) is not None


def _is_command_plane_validated_path(rel: str) -> bool:
    return _matches_command_plane_validated_path(rel, COMMAND_PLANE_VALIDATED_PATHS)


def _is_noncanonical_command_plane_validated_path(rel: str) -> bool:
    return _matches_command_plane_validated_path(
        rel,
        COMMAND_PLANE_NONCANONICAL_VALIDATED_PATHS,
    )


def _is_derived_text_validated_path(rel: str) -> bool:
    return _matches_command_plane_validated_path(
        rel,
        COMMAND_PLANE_DERIVED_TEXT_VALIDATED_PATHS,
    )


def _matches_command_plane_validated_path(rel: str, paths: Sequence[str]) -> bool:
    if not paths:
        return True
    normalized = rel.strip().lstrip('./')
    for raw in paths:
        prefix = str(raw or '').strip().lstrip('./')
        if not prefix:
            continue
        if prefix.endswith('/'):
            if normalized.startswith(prefix):
                return True
            continue
        if normalized == prefix:
            return True
    return False

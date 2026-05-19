"""Fail when tracked workflow guidance reintroduces backend-specific workflow contracts."""

# ============================================================================
# Imports
# ============================================================================

import posixpath
import re
from collections.abc import Iterable
from collections.abc import Sequence
from pathlib import Path
from re import Match

from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.reporting.checks.command_lifecycle import run_no_arg_check_cli
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.repo.policy.checks.governance.agent_guide import (
    load_agent_guide_contract_policy,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.policy.paths import normalize_rel_path

# ============================================================================
# Bootstrap
# ============================================================================

ROOT_DEPENDENCY_PHRASES = (
    'repository truth',
    'source of truth',
    'lives under',
    'lives at',
    'lives in',
    'stored under',
    'stored at',
    'keep under',
    'keep in',
    'check in under',
    'checked in under',
    'canonical skill interface',
)
ROOT_SUBPATH_RE = re.compile(
    r'(?<![A-Za-z0-9_.-])\.(?:codex|[A-Za-z][A-Za-z0-9_-]*)/'
    r'(?:skills|commands|agents?|prompts)(?=[/\\` \t\r\n<>()\[\]{}:;,.!?-]|$)'
)

# ============================================================================
# Types and Constants
# ============================================================================

FORBIDDEN_MARKERS = (
    (
        '.codex/',
        re.compile(r'(?<![A-Za-z0-9_.-])\.codex(?=[/\\` \t\r\n<>()\[\]{}:;,.!?-]|$)'),
    ),
    (
        '.<backend>/',
        re.compile(
            r'(?<![A-Za-z0-9_.-])\.(?!codex/)[A-Za-z][A-Za-z0-9_-]*/'
            r'(?:skills|commands|agents?|prompts)(?=[/\\` \t\r\n<>()\[\]{}:;,.!?-]|$)'
        ),
    ),
    (
        'openspec init --tools <vendor>',
        re.compile(r'openspec\s+init\s+--tools\s+[A-Za-z0-9_-]+'),
    ),
)
NEGATION_PHRASES = (
    'must not',
    'must never',
    'do not',
    'without requiring',
    'not required',
    'not repository source of truth',
    'no vendor-specific',
    'disallowed',
    'forbidden',
)
BACKEND_SKILL_PATH_RE = re.compile(
    r'skills/[^/]+/agents/(?!interface\.ya?ml\b)[A-Za-z0-9_.-]+\.(?:yaml|yml)\b'
)
CANONICAL_SKILL_INTERFACE_PATH_RE = re.compile(
    r'^skills/[^/]+/agents/(?P<filename>[^/]+\.(?:yaml|yml))$'
)
SCAN_GLOBS = (
    'AGENTS.md',
    'README.md',
    'docs/**/*.md',
    'openspec/changes/**/*.md',
    'openspec/specs/**/*.md',
    'rules/**/*.md',
    'skills/**/*.md',
    'skills/**/agents/*.yaml',
    'skills/**/agents/*.yml',
    'tools/mcp/**/*.md',
)
_LINK_RE = re.compile(r'\[[^\]]+\]\((?P<target>[^)#\s>]+)(?:#[^)]+)?\)')
_INLINE_CODE_RE = re.compile(r'`([^`]+)`')
_ROOT_PATH_HINTS = (
    '.config/',
    '.githooks/',
    'AGENTS.md',
    'docs/',
    'examples/',
    'openspec/',
    'packages/',
    'resources/',
    'rules/',
    'skills/',
    'system/',
    'tests/',
    'tools/',
    'var/',
)
_AGENT_PROTOCOL_CONTEXT_EXEMPTIONS = (
    *NEGATION_PHRASES,
    'historical',
    'retired',
    'deprecated',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _scan_paths(root: Path) -> list[Path]:
    paths: list[Path] = []
    seen = set()
    for pattern in SCAN_GLOBS:
        for path in root.glob(pattern):
            if not path.is_file():
                continue
            rel = path.relative_to(root).as_posix()
            if rel in seen:
                continue
            seen.add(rel)
            paths.append(path)
    return sorted(paths)


def _collect_issues(root: Path, paths: Iterable[Path]) -> list[str]:
    issues: list[str] = []
    for path in paths:
        rel = path.relative_to(root).as_posix()
        skill_path_issue = _canonical_skill_interface_path_issue(rel)
        if skill_path_issue is not None:
            issues.append(skill_path_issue)
        try:
            lines = read_lines(path, encoding='utf-8')
        except OSError:
            continue
        for idx, line in enumerate(lines, start=1):
            for marker, pattern in FORBIDDEN_MARKERS:
                if pattern.search(line) is None:
                    continue
                if not _should_report_marker(marker=marker, line=line):
                    continue
                issues.append(f'{rel}:{idx} contains backend-specific workflow marker {marker!r}')
            if BACKEND_SKILL_PATH_RE.search(line) is None:
                issues.extend(
                    _collect_agent_protocol_reference_issues(
                        rel_path=rel,
                        line_no=idx,
                        line=line,
                    )
                )
                continue
            if _should_report_marker(marker='skills/<skill>/agents/<backend>.yaml', line=line):
                issues.append(
                    '{}:{} contains backend-specific workflow marker {!r}'.format(
                        rel,
                        idx,
                        'skills/<skill>/agents/<backend>.yaml',
                    )
                )
            issues.extend(
                _collect_agent_protocol_reference_issues(
                    rel_path=rel,
                    line_no=idx,
                    line=line,
                    skip_backend_specific=True,
                )
            )
    return issues


def _canonical_skill_interface_path_issue(rel: str) -> str | None:
    match = CANONICAL_SKILL_INTERFACE_PATH_RE.fullmatch(rel)
    if match is None:
        return None
    filename = str(match.group('filename'))
    if filename in {'interface.yaml', 'interface.yml'}:
        return None
    return (
        f'{rel} uses backend-specific canonical skill interface filename {filename!r}; '
        'tracked skill interfaces must use "interface.yaml"'
    )


def _should_report_marker(*, marker: str, line: str) -> bool:
    normalized = ' ' + ' '.join(str(line).lower().split()) + ' '
    if any(phrase in normalized for phrase in NEGATION_PHRASES):
        return False
    if marker == 'openspec init --tools <vendor>':
        return True
    if ROOT_SUBPATH_RE.search(normalized) is not None:
        return True
    return any(phrase in normalized for phrase in ROOT_DEPENDENCY_PHRASES)


def _collect_agent_protocol_reference_issues(
    *,
    rel_path: str,
    line_no: int,
    line: str,
    skip_backend_specific: bool = False,
) -> list[str]:
    normalized_line = ' ' + ' '.join(str(line).lower().split()) + ' '
    if any(token in normalized_line for token in _AGENT_PROTOCOL_CONTEXT_EXEMPTIONS):
        return []
    issues: list[str] = []
    seen = set()
    for candidate in _iter_agent_protocol_reference_paths(rel_path=rel_path, line=line):
        if candidate in seen or _matches_allowlisted_agent_protocol_surface(candidate):
            continue
        seen.add(candidate)
        if skip_backend_specific and BACKEND_SKILL_PATH_RE.search(candidate) is not None:
            continue
        issues.append(
            f'{rel_path}:{line_no} uses non-allowlisted `agents` path reference '
            f'{candidate!r}; keep `agents` guidance references confined to AGENTS.md, '
            'rules/agents/, docs/_meta/agent_* metadata, and '
            'skills/*/agents/interface.yaml surfaces'
        )
    return issues


def _iter_agent_protocol_reference_paths(*, rel_path: str, line: str) -> list[str]:
    paths: list[str] = []
    for match in _LINK_RE.finditer(line):
        resolved = _resolve_reference_token(rel_path=rel_path, token=str(match.group('target')))
        if _looks_like_agent_protocol_reference_path(resolved):
            paths.append(resolved)
    for match in _INLINE_CODE_RE.finditer(line):
        if _is_linked_code_span(line, match):
            continue
        resolved = _resolve_reference_token(rel_path=rel_path, token=str(match.group(1)))
        if _looks_like_agent_protocol_reference_path(resolved):
            paths.append(resolved)
    return paths


def _resolve_reference_token(*, rel_path: str, token: str) -> str:
    raw = str(token).strip()
    if not raw:
        return ''
    raw_parts = raw.split(maxsplit=1)
    raw = raw_parts[0].strip().strip('<>').rstrip('.,:;!?')
    if not raw or '://' in raw or raw.startswith(('mailto:', '#')):
        return ''
    if raw == 'AGENTS.md':
        return raw
    if '/' not in raw:
        return ''
    if raw.startswith(('./', '../')):
        base_dir = posixpath.dirname(rel_path)
        return normalize_rel_path(posixpath.normpath(posixpath.join(base_dir, raw)))
    if any(raw.startswith(prefix) for prefix in _ROOT_PATH_HINTS):
        return normalize_rel_path(raw)
    return normalize_rel_path(posixpath.normpath(posixpath.join(posixpath.dirname(rel_path), raw)))


def _looks_like_agent_protocol_reference_path(path: str) -> bool:
    parts = tuple(part for part in normalize_rel_path(path).split('/') if part)
    if not parts:
        return False
    if parts[-1] == 'AGENTS.md':
        return True
    return 'agents' in parts or 'agent_directives' in parts or parts[-1] == 'agent_manifest.json'


def _matches_allowlisted_agent_protocol_surface(path: str) -> bool:
    policy = load_agent_guide_contract_policy()
    normalized = normalize_rel_path(path)
    if normalized in policy.AGENT_PROTOCOL_SURFACE_EXACT_PATHS:
        return True
    if any(normalized.startswith(prefix) for prefix in policy.AGENT_PROTOCOL_SURFACE_PREFIX_PATHS):
        return True
    return matches_any_path_glob(normalized, policy.AGENT_PROTOCOL_SURFACE_GLOB_PATHS)


def _is_linked_code_span(line: str, match: Match[str]) -> bool:
    start, end = match.span()
    return start > 0 and line[start - 1] == '[' and line[end:].startswith('](')


def _run_backend_contract_check() -> int:
    root = repo_root()
    issues = _collect_issues(root, _scan_paths(root))
    return emit_issue_check_outcome(
        'Agent backend contract',
        issues=issues,
        hint='use shared tracked skills under skills/ and backend-neutral repo guidance',
    )


# ============================================================================
# Main
# ============================================================================


def main(
    argv: Sequence[str] | None = None,
    *,
    command_name: str = build_command_plane_tool_text('control-plane.check.backend'),
) -> int:
    """CLI entrypoint."""
    return run_no_arg_check_cli(
        'Agent backend contract',
        argv,
        usage=command_name,
        description='Fail when tracked workflow guidance reintroduces backend-specific workflow contracts.',
        run_check=_run_backend_contract_check,
    )

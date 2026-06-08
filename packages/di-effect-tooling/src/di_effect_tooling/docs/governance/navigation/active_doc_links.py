"""Documentation active-doc-links governance runtime.

Responsibility: validate active-document OpenSpec links against live capability surfaces.
Usage: imported by ``di_effect_tooling.docs.checks.commands.governance`` and focused package tests.
Boundary: content parsing, link validation, and report emission only; CLI parsing stays elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Iterable
from collections.abc import Sequence
from pathlib import Path
from re import Match

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check
from di_effect_tooling.repo.paths.strings import normalize_repo_path
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

_ACTIVE_DOC_PREFIXES = (
    'docs/architecture/',
    'docs/guides/',
    'docs/decisions/adr/accepted/',
    'docs/decisions/dec/accepted/',
    'docs/operations/',
    'docs/planning/',
    'docs/portal/',
)
_INACTIVE_DOC_PREFIXES = (
    'docs/decisions/adr/archive/',
    'docs/decisions/dec/archive/',
    'docs/studies/',
)
_FRONTMATTER_DELIM = '---'
_KEY_VALUE_RE = re.compile(r'^(?P<key>[A-Za-z0-9_-]+):\s*(?P<value>.*)$')
_LIST_ITEM_RE = re.compile(r'^-\s*(?P<value>.+)$')
_BODY_SPEC_PATH_RE = re.compile(
    r'(?P<path>(?:\./)?openspec/specs/(?P<owner>[A-Za-z0-9_.<>-]+)/spec\.md)'
)
_ALLOWED_BODY_SPEC_PLACEHOLDERS = frozenset({'<capability>'})
_QUOTED_TOKEN_MIN_LEN = 2

# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Execute the active-doc OpenSpec spec-link workflow."""
    raw_paths = tuple(string_sequence(args.paths))
    paths = raw_paths or None
    root = repo_root()
    issues = _collect_active_doc_link_issues(root, paths)
    return emit_issue_check(
        'Active doc OpenSpec spec-link',
        root,
        collect_issues=lambda _root: issues,
        hint='point active docs to live capability-local spec.md surfaces only',
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _is_active_doc(rel_path: str) -> bool:
    normalized = normalize_repo_path(rel_path)
    if not normalized.endswith('.md'):
        return False
    if normalized.startswith(_INACTIVE_DOC_PREFIXES):
        return False
    return normalized.startswith(_ACTIVE_DOC_PREFIXES)


def _iter_targets(root: Path, paths: Sequence[str] | None = None) -> Iterable[Path]:
    candidates: list[Path] = []
    seen = set()
    if paths:
        raw_paths = [Path(item) for item in paths if str(item).strip()]
    else:
        raw_paths = list((root / 'docs').rglob('*.md'))
    for raw_path in raw_paths:
        path = raw_path if raw_path.is_absolute() else root / raw_path
        if path.is_dir():
            for nested in sorted(path.rglob('*.md')):
                rel = nested.relative_to(root).as_posix()
                if not _is_active_doc(rel) or rel in seen:
                    continue
                seen.add(rel)
                candidates.append(nested)
            continue
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        if not _is_active_doc(rel) or rel in seen:
            continue
        seen.add(rel)
        candidates.append(path)
    return sorted(candidates)


def _frontmatter_lines(text: str) -> list[tuple[int, str]]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != _FRONTMATTER_DELIM:
        return []
    collected: list[tuple[int, str]] = []
    for line_no, line in enumerate(lines[1:], 2):
        if line.strip() == _FRONTMATTER_DELIM:
            return collected
        collected.append((line_no, line))
    return []


def _strip_quotes(raw: str) -> str:
    token = str(raw or '').strip().rstrip(',')
    if len(token) >= _QUOTED_TOKEN_MIN_LEN and token[0] == token[-1] and token[0] in {'"', "'"}:
        return token[1:-1].strip()
    return token


def _parse_inline_list(raw: str) -> tuple[str, ...]:
    token = str(raw or '').strip()
    if not (token.startswith('[') and token.endswith(']')):
        return ()
    inner = token[1:-1].strip()
    if not inner:
        return ()
    values = []
    for chunk in inner.split(','):
        value = _strip_quotes(chunk)
        if value:
            values.append(value)
    return tuple(values)


def _extract_spec_links(text: str) -> list[tuple[int, str]]:
    lines = _frontmatter_lines(text)
    if not lines:
        return []

    links: list[tuple[int, str]] = []
    state = _initial_spec_link_state()

    for line_no, line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        indent = _line_indent(line)
        key_match = _KEY_VALUE_RE.match(stripped)
        state = _normalize_spec_link_state(state, indent=indent, key_match=key_match)
        if not state['in_links']:
            state = _maybe_enter_links_block(
                state,
                line_no=line_no,
                indent=indent,
                key_match=key_match,
                links=links,
            )
            continue
        state = _consume_links_block_line(
            state,
            line_no=line_no,
            stripped=stripped,
            indent=indent,
            key_match=key_match,
            links=links,
        )
    return links


def _initial_spec_link_state() -> dict[str, int | bool]:
    return {
        'in_links': False,
        'links_indent': -1,
        'in_specs': False,
        'specs_indent': -1,
    }


def _line_indent(line: str) -> int:
    return len(line) - len(line.lstrip(' '))


def _normalize_spec_link_state(
    state: dict[str, int | bool],
    *,
    indent: int,
    key_match: Match[str] | None,
) -> dict[str, int | bool]:
    if bool(state['in_links']) and key_match is not None and indent <= int(state['links_indent']):
        return _initial_spec_link_state()
    if bool(state['in_specs']) and key_match is not None and indent <= int(state['specs_indent']):
        state['in_specs'] = False
        state['specs_indent'] = -1
    return state


def _maybe_enter_links_block(
    state: dict[str, int | bool],
    *,
    line_no: int,
    indent: int,
    key_match: Match[str] | None,
    links: list[tuple[int, str]],
) -> dict[str, int | bool]:
    if key_match is None or key_match.group('key') != 'links':
        return state
    inline_value = key_match.group('value').strip()
    if inline_value:
        links.extend((line_no, item) for item in _parse_inline_list(inline_value))
        return _initial_spec_link_state()
    state['in_links'] = True
    state['links_indent'] = indent
    state['in_specs'] = False
    state['specs_indent'] = -1
    return state


def _consume_links_block_line(
    state: dict[str, int | bool],
    *,
    line_no: int,
    stripped: str,
    indent: int,
    key_match: Match[str] | None,
    links: list[tuple[int, str]],
) -> dict[str, int | bool]:
    if bool(state['in_specs']):
        return _consume_specs_list_item(state, line_no=line_no, stripped=stripped, links=links)
    if key_match is not None and key_match.group('key') == 'specs':
        inline_value = key_match.group('value').strip()
        if inline_value:
            links.extend((line_no, item) for item in _parse_inline_list(inline_value))
            return state
        state['in_specs'] = True
        state['specs_indent'] = indent
        return state
    list_match = _LIST_ITEM_RE.match(stripped)
    if list_match is not None:
        _append_spec_link(links, line_no, list_match.group('value'))
    return state


def _consume_specs_list_item(
    state: dict[str, int | bool],
    *,
    line_no: int,
    stripped: str,
    links: list[tuple[int, str]],
) -> dict[str, int | bool]:
    list_match = _LIST_ITEM_RE.match(stripped)
    if list_match is not None:
        _append_spec_link(links, line_no, list_match.group('value'))
    return state


def _append_spec_link(links: list[tuple[int, str]], line_no: int, raw_value: str) -> None:
    value = _strip_quotes(raw_value)
    if value:
        links.append((line_no, value))


def _retired_spec_key_findings(rel_path: str, text: str) -> list[str]:
    findings: list[str] = []
    in_links = False
    links_indent = -1
    for line_no, line in _frontmatter_lines(text):
        stripped = line.strip()
        if not stripped:
            continue
        indent = _line_indent(line)
        key_match = _KEY_VALUE_RE.match(stripped)
        if in_links and key_match is not None and indent <= links_indent:
            in_links = False
        if not in_links:
            if (
                key_match is not None
                and key_match.group('key') == 'links'
                and not key_match.group('value').strip()
            ):
                in_links = True
                links_indent = indent
            continue
        if key_match is not None and key_match.group('key') == 'spec':
            findings.append(
                f'{rel_path}:{line_no}: frontmatter links.spec is retired; '
                'use links list entries or links.specs'
            )
    return findings


def _body_start_line(text: str) -> int:
    lines = text.splitlines()
    if not lines or lines[0].strip() != _FRONTMATTER_DELIM:
        return 1
    for line_no, line in enumerate(lines[1:], 2):
        if line.strip() == _FRONTMATTER_DELIM:
            return line_no + 1
    return 1


def _extract_body_spec_paths(text: str) -> list[tuple[int, str]]:
    matches: list[tuple[int, str]] = []
    start_line = _body_start_line(text)
    for line_no, line in enumerate(text.splitlines()[start_line - 1 :], start_line):
        matches.extend(
            (line_no, match.group('path')) for match in _BODY_SPEC_PATH_RE.finditer(line)
        )
    return matches


def _validate_spec_link(root: Path, rel_path: str, line_no: int, spec_path: str) -> str | None:
    normalized = normalize_repo_path(spec_path)
    if not normalized.startswith('openspec/specs/'):
        return None
    target = root / normalized
    if not target.is_file():
        return (
            f'{rel_path}:{line_no}: active doc references missing OpenSpec spec path `{normalized}`'
        )
    if target.name != 'spec.md':
        return f'{rel_path}:{line_no}: OpenSpec link `{normalized}` must resolve to a capability spec.md file'
    capability_dir = target.parent
    if not (capability_dir / 'capability.toml').is_file():
        return (
            f'{rel_path}:{line_no}: OpenSpec link `{normalized}` is not a live capability surface; '
            'current docs must point to capability-local spec.md files'
        )
    return None


def _validate_body_spec_reference(
    root: Path,
    rel_path: str,
    line_no: int,
    spec_path: str,
) -> str | None:
    normalized = normalize_repo_path(spec_path)
    match = _BODY_SPEC_PATH_RE.fullmatch(normalized)
    if match is None:
        return None
    owner = str(match.group('owner') or '').strip()
    if owner.startswith('<') and owner.endswith('>'):
        if owner in _ALLOWED_BODY_SPEC_PLACEHOLDERS:
            return None
        return (
            f'{rel_path}:{line_no}: OpenSpec placeholder `{owner}` is retired; '
            'use `<capability>` or a live capability name'
        )
    return _validate_spec_link(root, rel_path, line_no, normalized)


def _collect_active_doc_link_issues(
    root: Path,
    paths: Sequence[str] | None = None,
) -> list[str]:
    issues: list[str] = []
    for path in _iter_targets(root, paths):
        rel = path.relative_to(root).as_posix()
        text = read_text(path, encoding='utf-8')
        issues.extend(_retired_spec_key_findings(rel, text))
        for line_no, spec_path in _extract_spec_links(text):
            issue = _validate_spec_link(root, rel, line_no, spec_path)
            if issue is not None:
                issues.append(issue)
        for line_no, spec_path in _extract_body_spec_paths(text):
            issue = _validate_body_spec_reference(root, rel, line_no, spec_path)
            if issue is not None:
                issues.append(issue)
    return issues

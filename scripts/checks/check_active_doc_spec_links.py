#!/usr/bin/env python
"""Fail when active docs reference retired or missing live OpenSpec spec paths."""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

ACTIVE_DOC_PREFIXES = (
    'docs/architecture/',
    'docs/guides/',
    'docs/adr/accepted/',
    'docs/dec/accepted/',
    'docs/onboarding/',
    'docs/operations/',
    'docs/planning/',
    'docs/portal/',
)
INACTIVE_DOC_PREFIXES = (
    'docs/adr/archives/',
    'docs/dec/archives/',
    'docs/studies/',
)
FRONTMATTER_DELIM = '---'
KEY_VALUE_RE = re.compile(r'^(?P<key>[A-Za-z0-9_-]+):\s*(?P<value>.*)$')
LIST_ITEM_RE = re.compile(r'^-\s*(?P<value>.+)$')
BODY_SPEC_PATH_RE = re.compile(r'(?P<path>openspec/specs/(?P<owner>[A-Za-z0-9_.<>-]+)/spec\.md)')
ALLOWED_BODY_SPEC_PLACEHOLDERS = frozenset({'<capability>'})

# ============================================================================
# Helpers
# ============================================================================


def _is_active_doc(rel_path: str) -> bool:
    """Return whether one path belongs to the active governed doc surface."""
    normalized = str(rel_path or '').strip().replace('\\', '/').lstrip('./')
    if not normalized.endswith('.md'):
        return False
    if normalized.startswith(INACTIVE_DOC_PREFIXES):
        return False
    return normalized.startswith(ACTIVE_DOC_PREFIXES)


def _iter_targets(root: Path, paths: Optional[Sequence[str]] = None) -> Iterable[Path]:
    """Yield unique active markdown targets in deterministic order."""
    candidates: List[Path] = []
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


def _frontmatter_lines(text: str) -> List[Tuple[int, str]]:
    """Return numbered frontmatter lines when a YAML-style header exists."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != FRONTMATTER_DELIM:
        return []
    collected: List[Tuple[int, str]] = []
    for line_no, line in enumerate(lines[1:], 2):
        if line.strip() == FRONTMATTER_DELIM:
            return collected
        collected.append((line_no, line))
    return []


def _strip_quotes(raw: str) -> str:
    """Return one token without surrounding quotes or trailing commas."""
    token = str(raw or '').strip().rstrip(',')
    if len(token) >= 2 and token[0] == token[-1] and token[0] in {'"', "'"}:
        return token[1:-1].strip()
    return token


def _parse_inline_list(raw: str) -> Tuple[str, ...]:
    """Return string items from a compact YAML list literal."""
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


def _extract_spec_links(text: str) -> List[Tuple[int, str]]:
    """Extract frontmatter OpenSpec spec links with source line numbers."""
    lines = _frontmatter_lines(text)
    if not lines:
        return []

    links: List[Tuple[int, str]] = []
    in_links = False
    links_indent = -1
    in_specs = False
    specs_indent = -1

    for line_no, line in lines:
        stripped = line.strip()
        indent = len(line) - len(line.lstrip(' '))
        if not stripped:
            continue
        key_match = KEY_VALUE_RE.match(stripped)

        if not in_links:
            if key_match is None or key_match.group('key') != 'links':
                continue
            inline_value = key_match.group('value').strip()
            if inline_value:
                for item in _parse_inline_list(inline_value):
                    links.append((line_no, item))
                continue
            in_links = True
            links_indent = indent
            in_specs = False
            continue

        if indent <= links_indent and key_match is not None:
            in_links = False
            in_specs = False
            if key_match.group('key') != 'links':
                continue

        if not in_links:
            continue

        if in_specs and indent <= specs_indent and key_match is not None:
            in_specs = False

        if in_specs:
            list_match = LIST_ITEM_RE.match(stripped)
            if list_match is not None:
                links.append((line_no, _strip_quotes(list_match.group('value'))))
            continue

        if key_match is not None and key_match.group('key') == 'spec':
            value = _strip_quotes(key_match.group('value'))
            if value:
                links.append((line_no, value))
            continue

        if key_match is not None and key_match.group('key') == 'specs':
            value = key_match.group('value').strip()
            if value:
                for item in _parse_inline_list(value):
                    links.append((line_no, item))
                continue
            in_specs = True
            specs_indent = indent
            continue

        list_match = LIST_ITEM_RE.match(stripped)
        if list_match is not None:
            links.append((line_no, _strip_quotes(list_match.group('value'))))
    return links


def _body_start_line(text: str) -> int:
    """Return the 1-based line number where body content begins."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != FRONTMATTER_DELIM:
        return 1
    for line_no, line in enumerate(lines[1:], 2):
        if line.strip() == FRONTMATTER_DELIM:
            return line_no + 1
    return 1


def _extract_body_spec_paths(text: str) -> List[Tuple[int, str]]:
    """Extract OpenSpec spec path references from active doc body text."""
    matches: List[Tuple[int, str]] = []
    start_line = _body_start_line(text)
    for line_no, line in enumerate(text.splitlines()[start_line - 1 :], start_line):
        for match in BODY_SPEC_PATH_RE.finditer(line):
            matches.append((line_no, match.group('path')))
    return matches


def _validate_spec_link(root: Path, rel_path: str, line_no: int, spec_path: str) -> Optional[str]:
    """Return one validation error for an OpenSpec spec path, if any."""
    normalized = str(spec_path or '').strip().replace('\\', '/')
    if not normalized.startswith('openspec/specs/'):
        return None
    target = root / normalized
    if not target.is_file():
        return '{0}:{1}: active doc references missing OpenSpec spec path `{2}`'.format(
            rel_path,
            line_no,
            normalized,
        )
    if target.name != 'spec.md':
        return '{0}:{1}: OpenSpec link `{2}` must resolve to a capability spec.md file'.format(
            rel_path,
            line_no,
            normalized,
        )
    capability_dir = target.parent
    if not (capability_dir / 'capability.toml').is_file():
        return (
            '{0}:{1}: OpenSpec link `{2}` is not a live capability surface; '
            'current docs must point to capability-local spec.md files'
        ).format(
            rel_path,
            line_no,
            normalized,
        )
    return None


def _validate_body_spec_reference(
    root: Path,
    rel_path: str,
    line_no: int,
    spec_path: str,
) -> Optional[str]:
    """Validate one OpenSpec spec path reference found in active doc body text."""
    normalized = str(spec_path or '').strip().replace('\\', '/')
    match = BODY_SPEC_PATH_RE.fullmatch(normalized)
    if match is None:
        return None
    owner = str(match.group('owner') or '').strip()
    if owner.startswith('<') and owner.endswith('>'):
        if owner in ALLOWED_BODY_SPEC_PLACEHOLDERS:
            return None
        return (
            '{0}:{1}: OpenSpec placeholder `{2}` is retired; '
            'use `<capability>` or a live capability name'
        ).format(
            rel_path,
            line_no,
            owner,
        )
    return _validate_spec_link(root, rel_path, line_no, normalized)


def _collect_issues(root: Path, paths: Optional[Sequence[str]] = None) -> List[str]:
    """Collect active-doc OpenSpec spec-link drift issues."""
    issues: List[str] = []
    for path in _iter_targets(root, paths):
        rel = path.relative_to(root).as_posix()
        text = read_text(path, encoding='utf-8-sig', errors='replace')
        for line_no, spec_path in _extract_spec_links(text):
            issue = _validate_spec_link(root, rel, line_no, spec_path)
            if issue is not None:
                issues.append(issue)
        for line_no, spec_path in _extract_body_spec_paths(text):
            issue = _validate_body_spec_reference(root, rel, line_no, spec_path)
            if issue is not None:
                issues.append(issue)
    return issues


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    issues = _collect_issues(repo_root(), list(argv or sys.argv[1:]) or None)
    if issues:
        emit_check_failure_report(
            'Active doc OpenSpec spec-link',
            issues=issues,
            hint='point active docs to live capability-local spec.md surfaces only',
        )
        return 1
    emit_check_success('Active doc OpenSpec spec-link')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

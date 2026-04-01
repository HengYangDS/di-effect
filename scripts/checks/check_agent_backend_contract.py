#!/usr/bin/env python
"""Fail when live workflow guidance reintroduces backend-specific workflow contracts."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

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

ROOT_DEPENDENCY_PHRASES = (
    ' use ',
    ' uses ',
    ' using ',
    ' under ',
    ' receive ',
    ' receives ',
    ' regenerate ',
    ' regenerated ',
    ' required ',
    ' source of truth',
    ' repository truth',
    ' lives in ',
    ' lives under ',
    ' live under ',
    ' live at ',
    ' default ',
    ' defaults ',
    ' lives at ',
)

ROOT_SUBPATH_RE = re.compile(
    r'\.[A-Za-z][A-Za-z0-9_-]*/(?:skills|commands|agents?|prompts)(?:[/\\` ]|$)'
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
    'docs/guides/**/*.md',
    'docs/dec/**/*.md',
    'openspec/changes/README.md',
    'openspec/changes/template.md',
    'openspec/specs/**/*.md',
    'rules/agents/**/*.md',
    'skills/**/*.md',
    'skills/**/agents/*.yaml',
    'skills/**/agents/*.yml',
    'tools/mcp/**/*.md',
)

# ============================================================================
# Helpers
# ============================================================================


def _scan_paths(root: Path) -> List[Path]:
    """Return unique live workflow guidance paths."""
    paths: List[Path] = []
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


def _collect_issues(root: Path, paths: Iterable[Path]) -> List[str]:
    """Collect backend-specific workflow marker issues."""
    issues: List[str] = []
    for path in paths:
        rel = path.relative_to(root).as_posix()
        skill_path_issue = _canonical_skill_interface_path_issue(rel)
        if skill_path_issue is not None:
            issues.append(skill_path_issue)
        try:
            lines = read_text(path, encoding='utf-8-sig', errors='replace').splitlines()
        except OSError:
            continue
        for idx, line in enumerate(lines, start=1):
            for marker, pattern in FORBIDDEN_MARKERS:
                if pattern.search(line) is None:
                    continue
                if not _should_report_marker(marker=marker, line=line):
                    continue
                issues.append(
                    '{0}:{1} contains backend-specific workflow marker {2!r}'.format(
                        rel,
                        idx,
                        marker,
                    )
                )
            if BACKEND_SKILL_PATH_RE.search(line) is None:
                continue
            if not _should_report_marker(marker='skills/<skill>/agents/<backend>.yaml', line=line):
                continue
            issues.append(
                '{0}:{1} contains backend-specific workflow marker {2!r}'.format(
                    rel,
                    idx,
                    'skills/<skill>/agents/<backend>.yaml',
                )
            )
    return issues


def _canonical_skill_interface_path_issue(rel: str) -> Optional[str]:
    """Return an issue when a tracked skill YAML path encodes a backend name."""
    match = CANONICAL_SKILL_INTERFACE_PATH_RE.fullmatch(rel)
    if match is None:
        return None
    filename = str(match.group('filename'))
    if filename in {'interface.yaml', 'interface.yml'}:
        return None
    return (
        '{0} uses backend-specific canonical skill interface filename {1!r}; '
        'tracked skill interfaces must use "interface.yaml"'.format(rel, filename)
    )


def _should_report_marker(*, marker: str, line: str) -> bool:
    """Return True when one line uses a marker as positive workflow guidance."""
    normalized = ' ' + ' '.join(str(line).lower().split()) + ' '
    if any(phrase in normalized for phrase in NEGATION_PHRASES):
        return False
    if marker == 'openspec init --tools <vendor>':
        return True
    if ROOT_SUBPATH_RE.search(normalized) is not None:
        return True
    return any(phrase in normalized for phrase in ROOT_DEPENDENCY_PHRASES)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    issues = _collect_issues(root, _scan_paths(root))
    if issues:
        emit_check_failure_report(
            'Agent backend contract',
            issues=issues,
            hint='use shared tracked skills under skills/ and backend-neutral repo guidance',
        )
        return 1
    emit_check_success('Agent backend contract')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

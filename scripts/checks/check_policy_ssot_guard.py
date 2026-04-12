#!/usr/bin/env python
"""Check policy modules for SSOT/DRY anti-patterns.

Exit codes:
  0: ok
  1: violations found
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Iterable
from typing import List

from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

_POLICY_ROOT = Path('packages') / 'di-effect-tooling' / 'src' / 'di_effect_tooling'
_FORBIDDEN_LINE_PATTERNS = (
    ('private default constants', re.compile(r'^\s*_DEFAULT_')),
    ('fallback keyword usage', re.compile(r'\bfallback\s*=')),
)
_STRICT_MODULE_REL_PATHS = (
    Path('packages')
    / 'di-effect-tooling'
    / 'src'
    / 'di_effect_tooling'
    / 'mcp'
    / 'runtime'
    / 'spec.py',
    Path('packages')
    / 'di-effect-tooling'
    / 'src'
    / 'di_effect_tooling'
    / 'packaging'
    / 'pyproject_io.py',
)
_STRICT_MODULE_FORBIDDEN_PATTERNS = (
    ('implicit default via dict.get', re.compile(r'\.get\([^)]*,\s*(\{\}|\[\]|None)\)')),
    ('implicit project-table lookup', re.compile(r"\.get\('project'\)")),
)
_MCP_STRICT_MODULE_REL_PATHS = (
    Path('scripts') / 'run' / 'run_agentic_workflow.py',
    Path('scripts') / 'maintenance' / 'run_destructive_refactor_lane.py',
    Path('scripts') / 'ops' / 'bootstrap_agentic_team_workspace.py',
    Path('scripts') / 'maintenance' / 'autonomous_evolve.py',
    Path('scripts') / 'run' / 'run_mcp_inspector.py',
)
_MCP_STRICT_FORBIDDEN_PATTERNS = (
    (
        'hardcoded MCP profile literal',
        re.compile(
            r"['\"](agentic-core|agentic-verify|agentic-memory|agentic-team|agentic-team-gitlab|docs-memory|data-platform)['\"]"
        ),
    ),
    (
        'hardcoded MCP profile fallback list',
        re.compile(r'_MCP_ALLOWED_PROFILES_FALLBACK'),
    ),
    (
        'hardcoded default MCP profile constant',
        re.compile(r'DEFAULT_MCP_PROFILE\s*='),
    ),
)

# ============================================================================
# Helpers
# ============================================================================


def _iter_policy_files(root: Path) -> Iterable[Path]:
    """Yield policy module files under di-effect-tooling."""
    policy_root = (root / _POLICY_ROOT).resolve()
    if not policy_root.exists():
        return ()
    return sorted(policy_root.rglob('*policy.py'))


def _collect_issues(root: Path) -> List[str]:
    """Collect SSOT/DRY guardrail issues from policy modules."""
    issues: List[str] = []
    for path in _iter_policy_files(root):
        try:
            lines = read_lines(path, encoding='utf-8')
        except OSError as exc:
            rel = path.relative_to(root).as_posix()
            issues.append(f'{rel}: read error: {exc}')
            continue
        rel = path.relative_to(root).as_posix()
        for line_number, line in enumerate(lines, start=1):
            for label, pattern in _FORBIDDEN_LINE_PATTERNS:
                if not pattern.search(line):
                    continue
                issues.append(f'{rel}:{line_number}: {label}: {line.strip()}')
    for rel_path in _STRICT_MODULE_REL_PATHS:
        path = (root / rel_path).resolve()
        if not path.exists():
            continue
        try:
            lines = read_lines(path, encoding='utf-8')
        except OSError as exc:
            issues.append(f'{rel_path.as_posix()}: read error: {exc}')
            continue
        rel = rel_path.as_posix()
        for line_number, line in enumerate(lines, start=1):
            for label, pattern in _STRICT_MODULE_FORBIDDEN_PATTERNS:
                if not pattern.search(line):
                    continue
                issues.append(f'{rel}:{line_number}: {label}: {line.strip()}')
    for rel_path in _MCP_STRICT_MODULE_REL_PATHS:
        path = (root / rel_path).resolve()
        if not path.exists():
            continue
        try:
            lines = read_lines(path, encoding='utf-8')
        except OSError as exc:
            issues.append(f'{rel_path.as_posix()}: read error: {exc}')
            continue
        rel = rel_path.as_posix()
        for line_number, line in enumerate(lines, start=1):
            for label, pattern in _MCP_STRICT_FORBIDDEN_PATTERNS:
                if not pattern.search(line):
                    continue
                issues.append(f'{rel}:{line_number}: {label}: {line.strip()}')
    return issues


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    issues = _collect_issues(root)
    policy_module_count = len(list(_iter_policy_files(root)))
    if issues:
        emit_check_failure_report(
            'Policy SSOT Guard',
            rows=[('Policy modules', policy_module_count)],
            issues=issues,
            hint=(
                'Remove private defaults/fallback reads and hardcoded MCP profile literals; '
                'use strict key checks with a single config source.'
            ),
        )
        return 1
    emit_check_success('Policy SSOT guard')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

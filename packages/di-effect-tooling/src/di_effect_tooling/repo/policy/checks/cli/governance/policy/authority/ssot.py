"""Check policy modules for SSOT/DRY anti-patterns.

Exit codes:
  0: ok
  1: violations found
"""

# ============================================================================
# Imports
# ============================================================================

import ast
import re
import subprocess
from collections.abc import Iterable
from pathlib import Path
from re import Pattern
from shutil import which

from di_effect_stdlib.io.text import read_lines
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.mcp.runtime.assembly.load import load_mcp_assembly
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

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
    / 'configuration'
    / 'runtime_spec'
    / 'model.py',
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
    _POLICY_ROOT / 'repo' / 'tool_stack' / 'defaults.py',
    _POLICY_ROOT / 'openspec' / 'cli' / 'full_chain_drill.py',
    _POLICY_ROOT / 'repo' / 'opportunity' / 'cli' / 'refactor_destructive_lane.py',
    _POLICY_ROOT / 'repo' / 'commands' / 'ops' / 'bootstrap_agentic_team_workspace.py',
    _POLICY_ROOT / 'repo' / 'commands' / 'maintenance' / 'autonomy' / 'evolve.py',
    _POLICY_ROOT / 'mcp' / 'cli' / 'commands' / 'inspection.py',
)
_MCP_STRICT_STATIC_FORBIDDEN_PATTERNS = (
    ('hardcoded MCP profile fallback list', re.compile(r'_MCP_ALLOWED_PROFILES_FALLBACK')),
    ('hardcoded default MCP profile constant', re.compile(r'DEFAULT_MCP_PROFILE\s*=')),
)
_LOADER_SCOPE_SSOT_REL_ROOTS = (
    _POLICY_ROOT / 'repo' / 'python_portability',
    _POLICY_ROOT / 'repo' / 'policy' / 'checks',
    _POLICY_ROOT / 'repo' / 'policy' / 'checks' / 'surfaces',
    _POLICY_ROOT / 'repo' / 'policy' / 'contracts',
    Path('tests') / 'unit' / 'di_effect_tooling' / 'repo' / 'python_portability',
    Path('tests') / 'unit' / 'di_effect_tooling' / 'repo' / 'policy' / 'checks',
    Path('tests') / 'unit' / 'di_effect_tooling' / 'repo' / 'policy' / 'checks' / 'surfaces',
    Path('tests') / 'unit' / 'di_effect_tooling' / 'repo' / 'policy' / 'contracts',
)
_LOADER_LIKE_CALL_PATTERN = re.compile(r'^(?:_?load_[A-Za-z0-9_]+|get_[A-Za-z0-9_]+_hint)$')
_SSOT_CHECK_REGISTRY_REL_PATH = Path('docs') / 'guides' / 'reference' / 'runbook-registry.md'
_SSOT_CHECK_ID_PATTERN = re.compile(r'\bSSOT-\d{2}[A-Z]?\b')
_SSOT_CHECK_ROW_PATTERN = re.compile(r'^\|\s*(SSOT-\d{2}[A-Z]?)\s*\|')
_GIT_EXECUTABLE = which('git')
_TEXT_SCAN_EXCLUDED_PARTS = frozenset(
    {
        '.git',
        '.mypy_cache',
        '.pixi',
        '.pytest_cache',
        '.ruff_cache',
        '.tox',
        '.venv',
        'node_modules',
        'var',
    }
)
_TEXT_SCAN_EXCLUDED_SUFFIXES = frozenset(
    {
        '.gif',
        '.gz',
        '.ico',
        '.jar',
        '.jpg',
        '.jpeg',
        '.lock',
        '.pdf',
        '.png',
        '.pyc',
        '.sqlite',
        '.svg',
        '.webp',
        '.zip',
    }
)

# ============================================================================
# Private Helpers
# ============================================================================


def _iter_policy_files(root: Path) -> Iterable[Path]:
    policy_root = (root / _POLICY_ROOT).resolve()
    if not policy_root.exists():
        return ()
    return sorted(policy_root.rglob('*policy.py'))


def _iter_loader_scope_ssot_files(root: Path) -> Iterable[Path]:
    files: set[Path] = set()
    for rel_root in _LOADER_SCOPE_SSOT_REL_ROOTS:
        base = (root / rel_root).resolve()
        if not base.exists():
            continue
        files.update(path for path in base.rglob('*.py') if path.is_file())
    return sorted(files)


def _iter_tracked_text_candidates(root: Path) -> Iterable[Path]:
    try:
        if _GIT_EXECUTABLE is None:
            raise OSError('git executable not found')
        git_root = subprocess.run(  # noqa: S603 - git executable is resolved by shutil.which.
            (_GIT_EXECUTABLE, 'rev-parse', '--show-toplevel'),
            cwd=root,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        if Path(git_root).resolve() != root.resolve():
            raise subprocess.CalledProcessError(
                1, (_GIT_EXECUTABLE, 'rev-parse', '--show-toplevel')
            )
        result = subprocess.run(  # noqa: S603 - git executable is resolved by shutil.which.
            (_GIT_EXECUTABLE, 'ls-files'),
            cwd=root,
            check=True,
            capture_output=True,
            text=True,
        )
        rel_paths = tuple(line.strip() for line in result.stdout.splitlines() if line.strip())
    except (OSError, subprocess.CalledProcessError):
        rel_paths = tuple(
            path.relative_to(root).as_posix() for path in root.rglob('*') if path.is_file()
        )
    candidates: list[Path] = []
    for rel in rel_paths:
        rel_path = Path(rel)
        parts = set(rel_path.parts)
        if parts & _TEXT_SCAN_EXCLUDED_PARTS:
            continue
        if rel_path.suffix.lower() in _TEXT_SCAN_EXCLUDED_SUFFIXES:
            continue
        if rel.startswith('docs/') and '/archive/' in rel:
            continue
        if rel.startswith('openspec/changes/archive/'):
            continue
        candidates.append(root / rel_path)
    return sorted(candidates)


def _registered_ssot_check_ids(root: Path) -> set[str]:
    registry = root / _SSOT_CHECK_REGISTRY_REL_PATH
    try:
        lines = read_lines(registry, encoding='utf-8')
    except OSError:
        return set()
    return {
        match.group(1)
        for line in lines
        if (match := _SSOT_CHECK_ROW_PATTERN.match(line.strip())) is not None
    }


def _collect_ssot_check_id_issues(root: Path) -> list[str]:
    registered_ids = _registered_ssot_check_ids(root)
    issues: list[str] = []
    for path in _iter_tracked_text_candidates(root):
        rel = path.relative_to(root).as_posix()
        try:
            lines = read_lines(path, encoding='utf-8')
        except (OSError, UnicodeDecodeError):
            continue
        for line_number, line in enumerate(lines, start=1):
            for match in _SSOT_CHECK_ID_PATTERN.finditer(line):
                check_id = match.group(0)
                if check_id in registered_ids:
                    continue
                issues.append(
                    f'{rel}:{line_number}: unregistered SSOT check id {check_id}: {line.strip()}'
                )
    return issues


def _build_mcp_profile_literal_pattern(root: Path) -> Pattern[str] | None:
    try:
        assembly = load_mcp_assembly(root=root)
    except Exception:  # noqa: BLE001 - guard should still run on partial fixture layouts
        return None
    profile_names = sorted(
        {str(name) for name in assembly.available_profiles()},
        key=lambda value: (-len(value), value),
    )
    if not profile_names:
        return None
    alternation = '|'.join(re.escape(name) for name in profile_names)
    return re.compile(rf"['\"]({alternation})['\"]")


def _assigned_names(target: ast.AST) -> Iterable[str]:
    if isinstance(target, ast.Name):
        name = str(target.id or '').strip()
        if name:
            yield name
        return
    if isinstance(target, (ast.List, ast.Tuple)):
        for child in target.elts:
            yield from _assigned_names(child)


def _call_name(node: ast.Call) -> str:
    func = node.func
    if isinstance(func, ast.Name):
        return str(func.id or '').strip()
    if isinstance(func, ast.Attribute):
        return str(func.attr or '').strip()
    return ''


def _expr_is_loader_derived(value: ast.AST, *, derived_names: set[str]) -> bool:
    for node in ast.walk(value):
        if isinstance(node, ast.Name) and str(node.id or '').strip() in derived_names:
            return True
        if isinstance(node, ast.Call) and _LOADER_LIKE_CALL_PATTERN.match(_call_name(node)):
            return True
    return False


def _collect_loader_scope_issues(root: Path) -> list[str]:
    issues: list[str] = []
    for path in _iter_loader_scope_ssot_files(root):
        rel = path.relative_to(root).as_posix()
        try:
            text = read_text(path, encoding='utf-8')
            lines = read_lines(path, encoding='utf-8')
        except OSError as exc:
            issues.append(f'{rel}: read error: {exc}')
            continue
        try:
            tree = ast.parse(text, filename=rel)
        except SyntaxError as exc:
            issues.append(
                '{}:{}: syntax error while scanning module-scope loader-derived state: {}'.format(
                    rel,
                    int(exc.lineno or 1),
                    str(exc.msg or 'syntax error'),
                )
            )
            continue
        derived_names: set[str] = set()
        for node in tree.body:
            value = None
            targets = []
            if isinstance(node, ast.Assign):
                value = node.value
                targets = list(node.targets)
            elif isinstance(node, ast.AnnAssign) and node.value is not None:
                value = node.value
                targets = [node.target]
            if value is None:
                continue
            names = tuple(name for target in targets for name in _assigned_names(target))
            if not names:
                continue
            if not _expr_is_loader_derived(value, derived_names=derived_names):
                continue
            derived_names.update(names)
            line_text = lines[node.lineno - 1].strip() if 0 < node.lineno <= len(lines) else ''
            issues.append(
                '{}:{}: module-scope loader-derived assignment creates a second truth for {}: {}'.format(
                    rel,
                    int(node.lineno or 1),
                    ', '.join(names),
                    line_text,
                )
            )
    return issues


def _collect_issues(root: Path) -> list[str]:  # noqa: C901, PLR0912
    issues: list[str] = []
    mcp_profile_literal_pattern = _build_mcp_profile_literal_pattern(root)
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
            if mcp_profile_literal_pattern is not None and mcp_profile_literal_pattern.search(line):
                issues.append(f'{rel}:{line_number}: hardcoded MCP profile literal: {line.strip()}')
            for label, pattern in _MCP_STRICT_STATIC_FORBIDDEN_PATTERNS:
                if not pattern.search(line):
                    continue
                issues.append(f'{rel}:{line_number}: {label}: {line.strip()}')
    issues.extend(_collect_loader_scope_issues(root))
    issues.extend(_collect_ssot_check_id_issues(root))
    return issues


def _summary_rows(root: Path) -> tuple[tuple[str, object], ...]:
    return (
        ('Policy modules', len(list(_iter_policy_files(root)))),
        ('Governed loader-scope modules', len(list(_iter_loader_scope_ssot_files(root)))),
        ('Registered SSOT check IDs', len(_registered_ssot_check_ids(root))),
    )


# ============================================================================
# Main
# ============================================================================

main = RootIssueCheck(
    'Policy SSOT Guard',
    collect_issues=_collect_issues,
    rows_provider=_summary_rows,
    hint=(
        'Remove private defaults/fallback reads, hardcoded MCP profile literals, loader-derived module-scope projections, and unregistered SSOT check ids; keep one strict config source and bind runtime collectors from that source at call time.'
    ),
    success_title='Policy SSOT guard',
    usage=build_command_plane_tool_text('repo.check.governance.policy-ssot'),
    description='Check policy modules for SSOT/DRY anti-patterns.',
)

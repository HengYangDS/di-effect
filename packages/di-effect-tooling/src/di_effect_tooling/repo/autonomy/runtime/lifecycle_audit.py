"""Autonomy process-lifecycle audit.

Responsibility: verify process-spawning primitives stay behind approved runtime ownership surfaces.
Usage: invoked by ``di-effect repo autonomy lifecycle-audit --strict`` and policy gates.
Boundary: static lifecycle governance only; it never starts or stops processes.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.checks.report import emit_check_notice
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.surface import strict_option
from di_effect_tooling.cli.runtime_support.contracts.targets import TARGETS_FILE_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.python.target_files import apply_scoped_target_strings
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Process lifecycle governance'
DEFAULT_INCLUDE_TESTS = True
_BASE_SCAN_ROOTS = ('packages', 'tools', 'examples')
_SCAN_ROOTS = (*_BASE_SCAN_ROOTS, 'tests') if DEFAULT_INCLUDE_TESTS else _BASE_SCAN_ROOTS
_ALLOWED_OWNER_PREFIXES = (
    'packages/di-effect-governance/src/di_effect_governance/kernel/adapters/filesystem/process.py',
    'packages/di-effect-tooling/src/di_effect_tooling/process/commands/execution/',
    'packages/di-effect-tooling/src/di_effect_tooling/evidence/',
    'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/host/processes.py',
    'packages/di-effect-tooling/src/di_effect_tooling/tools/runtime/container/',
    'packages/di-effect-cli/src/di_effect_cli/doctor/commands/init_command.py',
)
_PROCESS_ATTRS = ('Popen', 'run', 'call', 'check_call', 'check_output')
_OS_PROCESS_ATTRS = ('system', 'popen', 'spawnl', 'spawnlp', 'spawnv', 'spawnvp')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Audit process lifecycle governance for autonomy runtime surfaces.',
    add_completion=False,
)

PATHS_ARGUMENT = typer.Argument(None, help='Optional files or directories to scan.')


@app.command()
def run(
    ctx: typer.Context,
    strict: bool = strict_option(help_text='Fail on unowned process primitives.'),
    paths: List[str] = PATHS_ARGUMENT,
    targets_file: Optional[Path] = TARGETS_FILE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Audit process lifecycle ownership."""
    return run_local_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_strings,
        runner=run_process_lifecycle_audit,
    )


# ============================================================================
# Public API
# ============================================================================


def collect_process_lifecycle_issues(root: Path, paths: Sequence[str] = ()) -> List[str]:
    """Collect unowned process-lifecycle primitive usage."""
    issues: List[str] = []
    for path in _iter_python_targets(root, paths):
        if _is_allowed_owner(path, root):
            continue
        issues.extend(_collect_file_issues(path, root))
    return issues


def run_process_lifecycle_audit(args: object) -> int:
    """Run the lifecycle audit and emit a governed check report."""
    root = repo_root()
    issues = collect_process_lifecycle_issues(root, getattr(args, 'paths', ()) or ())
    strict = bool(getattr(args, 'strict', False))
    if issues and not strict:
        emit_check_notice(
            CHECK_TITLE,
            notice=f'non-strict findings: {len(issues)}',
        )
    return emit_issue_check_outcome(
        CHECK_TITLE,
        issues=issues,
        hint=(
            'route process execution through di_effect_tooling.process.commands.execution '
            'or another explicit runtime owner instead of direct subprocess/os process calls'
        ),
        success_detail='strict={}'.format('yes' if strict else 'no'),
        failed=bool(issues and strict),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_python_targets(root: Path, paths: Sequence[str]) -> Iterable[Path]:
    if paths:
        for raw in paths:
            candidate = Path(str(raw))
            if not candidate.is_absolute():
                candidate = root / candidate
            for item in _iter_candidate_python_paths(candidate):
                yield item
        return
    for rel_root in _SCAN_ROOTS:
        candidate = root / rel_root
        for item in _iter_candidate_python_paths(candidate):
            yield item


def _iter_candidate_python_paths(path: Path) -> Iterable[Path]:
    if not path.exists():
        return
    if path.is_file():
        if path.suffix == '.py':
            yield path
        return
    for item in sorted(path.rglob('*.py')):
        if '__pycache__' in item.parts:
            continue
        yield item


def _is_allowed_owner(path: Path, root: Path) -> bool:
    rel = path.relative_to(root).as_posix()
    if rel.startswith('tests/'):
        return True
    return any(rel.startswith(prefix) for prefix in _ALLOWED_OWNER_PREFIXES)


def _collect_file_issues(path: Path, root: Path) -> List[str]:
    try:
        tree = ast.parse(read_text(path, encoding='utf-8'), filename=str(path))
    except (SyntaxError, UnicodeDecodeError, OSError):
        return []
    aliases = _collect_module_aliases(tree)
    issues: List[str] = []
    rel = path.relative_to(root).as_posix()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = _call_name(node.func, aliases)
        if not name:
            continue
        if _is_process_primitive(name):
            line = int(getattr(node, 'lineno', 0))
            issues.append(f'{rel}:{line}: direct process primitive {name}')
    return issues


def _collect_module_aliases(tree: ast.AST) -> List[Tuple[str, str]]:
    aliases: List[Tuple[str, str]] = [('subprocess', 'subprocess'), ('os', 'os')]
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name in ('subprocess', 'os'):
                    aliases.append((alias.asname or alias.name, alias.name))
        elif isinstance(node, ast.ImportFrom) and node.module in ('subprocess', 'os'):
            for alias in node.names:
                aliases.append((alias.asname or alias.name, f'{node.module}.{alias.name}'))
    return aliases


def _call_name(node: ast.AST, aliases: Sequence[Tuple[str, str]]) -> str:
    if isinstance(node, ast.Name):
        for local_name, qualified in aliases:
            if node.id == local_name:
                return qualified
        return ''
    if not isinstance(node, ast.Attribute):
        return ''
    if isinstance(node.value, ast.Name):
        for local_name, qualified in aliases:
            if node.value.id == local_name:
                return f'{qualified}.{node.attr}'
    return ''


def _is_process_primitive(name: str) -> bool:
    if name.startswith('subprocess.'):
        return name.rsplit('.', 1)[-1] in _PROCESS_ATTRS
    if name.startswith('os.'):
        return name.rsplit('.', 1)[-1] in _OS_PROCESS_ATTRS
    return False


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)

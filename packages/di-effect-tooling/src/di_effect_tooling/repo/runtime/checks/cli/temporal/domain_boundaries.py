"""Enforce Temporal domain boundaries and remove residue-boundary imports."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Sequence

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
from di_effect_tooling.repo.paths.strings import relative_posix_path_or_empty
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root  # noqa: F401

# ============================================================================
# Types and Constants
# ============================================================================

_SCAN_ROOTS: Sequence[str] = ('packages', 'tests')
_SCAN_SUFFIXES: Sequence[str] = ('.py',)
_SCAN_EXCLUDE_PREFIXES: Sequence[str] = ('var/', 'openspec/changes/', '.git/', '__pycache__/')
_SCAN_EXCLUDE_PATHS: Sequence[str] = (
    'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/temporal/domain_boundaries.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/temporal/governance.py',
)
_FORBIDDEN_PATHS: Sequence[str] = (
    'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/worker.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/schedules/execution.py',
    'packages/di-effect-tooling/src/di_effect_tooling/autonomy',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/actions.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/config.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/facts.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/lifecycle.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/namespace.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/probes.py',
    'packages/di-effect-orchestration/src/di_effect_orchestration/temporal_autonomy.py',
    'packages/di-effect-orchestration/src/di_effect_orchestration/platforms/temporal_autonomy.py',
    'packages/di-effect-orchestration/src/di_effect_orchestration/workers/temporal_autonomy.py',
    'packages/di-effect-orchestration/src/di_effect_orchestration/workers/_temporal_autonomy_support.py',
    'packages/di-effect-orchestration/src/di_effect_orchestration/workers/temporal_autonomy_contracts.py',
    'packages/di-effect-orchestration/src/di_effect_orchestration/workers/temporal_autonomy_execution.py',
    'packages/di-effect-orchestration/src/di_effect_orchestration/workers/temporal_autonomy_naming.py',
    'packages/di-effect-orchestration/src/di_effect_orchestration/workers/temporal_autonomy_registry.py',
    'packages/di-effect-orchestration/src/di_effect_orchestration/workers/temporal_autonomy_runtime_facts.py',
    'packages/di-effect-orchestration/src/di_effect_orchestration/workers/temporal_autonomy_schedule.py',
    'packages/di-effect-orchestration/src/di_effect_orchestration/workers/temporal_autonomy_triggers.py',
)
_FORBIDDEN_IMPORT_TOKENS: Sequence[str] = (
    'di_effect_tooling.autonomy.temporal',
    'di_effect_orchestration.temporal_autonomy',
    'di_effect_orchestration.platforms.temporal_autonomy',
    'di_effect_orchestration.workers.temporal_autonomy',
    'di_effect_tooling.repo.temporal_runtime.' + 'tctl',
)
_REQUIRED_DOMAIN_TOKENS: Dict[str, Sequence[str]] = {
    'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/__main__.py': (
        'di_effect_tooling.repo.autonomy.artifacts.temporal',
        'di_effect_tooling.repo.temporal_runtime.common',
    ),
    'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/common.py': (
        'di_effect_tooling.repo.runtime.paths.root',
        'append_jsonl_mapping',
        'write_json_document',
    ),
    'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/admin': (
        'di_effect_governance.runtime.temporal.namespace',
        'di_effect_tooling.process.commands.execution.run',
        'di_effect_tooling.repo.tool_stack.defaults',
    ),
    'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/schedules/__main__.py': (
        'di_effect_orchestration.workers.temporal.naming',
        'di_effect_tooling.repo.autonomy.artifacts.temporal',
        'di_effect_tooling.repo.temporal_runtime.common',
    ),
    'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/worker': (
        'di_effect_tooling.repo.tool_stack.defaults',
        'di_effect_tooling.repo.autonomy.artifacts.temporal',
        'di_effect_tooling.repo.temporal_runtime.common',
    ),
    ('packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/governance_cycle'): (
        'di_effect_tooling.repo.autonomy.artifacts.temporal',
        'di_effect_tooling.repo.temporal_runtime.common',
    ),
}

# ============================================================================
# Private Helpers
# ============================================================================


def _should_skip(rel: str) -> bool:
    if not rel:
        return True
    if rel in _SCAN_EXCLUDE_PATHS:
        return True
    return rel.startswith(tuple(_SCAN_EXCLUDE_PREFIXES))


def _iter_scan_paths(root: Path) -> List[Path]:
    found: Dict[str, Path] = {}
    for rel_root in _SCAN_ROOTS:
        base = root / rel_root
        if not base.exists():
            continue
        for path in iter_repo_paths_by_suffix(base, suffixes=tuple(_SCAN_SUFFIXES)):
            rel = relative_posix_path_or_empty(root, path)
            if _should_skip(rel):
                continue
            found.setdefault(rel, path)
    return [found[key] for key in sorted(found)]


def _check_forbidden_paths(root: Path) -> List[str]:
    issues: List[str] = []
    for rel in _FORBIDDEN_PATHS:
        if (root / rel).exists():
            issues.append(f'forbidden_path_present:{rel}')
    return issues


def _check_forbidden_import_tokens(root: Path) -> List[str]:
    issues: List[str] = []
    for path in _iter_scan_paths(root):
        rel = relative_posix_path_or_empty(root, path)
        text = read_text(path, encoding='utf-8')
        for token in _FORBIDDEN_IMPORT_TOKENS:
            if token in text:
                issues.append(f'forbidden_import_token:{token}:{rel}')
    return issues


def _check_required_domain_tokens(root: Path) -> List[str]:
    issues: List[str] = []
    for rel, tokens in _REQUIRED_DOMAIN_TOKENS.items():
        path = root / rel
        if not path.exists():
            issues.append(f'missing_file:{rel}')
            continue
        text = _required_domain_scan_text(path)
        for token in tokens:
            if token not in text:
                issues.append(f'missing_required_domain_token:{token}:{rel}')
    return issues


def _required_domain_scan_text(path: Path) -> str:
    if path.is_file():
        return read_text(path, encoding='utf-8')
    parts = []
    for source_path in _required_domain_source_paths(path):
        parts.append(read_text(source_path, encoding='utf-8'))
    return '\n'.join(parts)


def _required_domain_source_paths(path: Path) -> List[Path]:
    if path.is_file():
        return [path]
    found: Dict[str, Path] = {}
    for source_path in iter_repo_paths_by_suffix(path, suffixes=tuple(_SCAN_SUFFIXES)):
        if '__pycache__' in source_path.parts:
            continue
        found.setdefault(source_path.as_posix(), source_path)
    return [found[key] for key in sorted(found)]


def _collect_issues(root: Path) -> List[str]:
    issues: List[str] = []
    issues.extend(_check_forbidden_paths(root))
    issues.extend(_check_forbidden_import_tokens(root))
    issues.extend(_check_required_domain_tokens(root))
    return issues


# ============================================================================
# Module State
# ============================================================================

CLI_CHECK = RootIssueCheck(
    'Temporal domain boundaries',
    collect_issues=_collect_issues,
    hint=(
        'bind Temporal runtime surfaces to orchestration/governance domain modules and '
        'remove residue'
    ),
    usage=build_command_plane_tool_text('repo.check.runtime.temporal.domain-boundaries'),
    description='Enforce Temporal domain boundaries and remove residue-boundary imports.',
)

# ============================================================================
# Main
# ============================================================================

main = issue_check_main(lambda: CLI_CHECK)

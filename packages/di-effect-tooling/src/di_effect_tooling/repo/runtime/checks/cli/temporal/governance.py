"""Enforce Temporal-only runtime governance and block non-Temporal scheduler regressions."""

# ruff: noqa: I001

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text_lines
from di_effect_tooling.cli.reporting.checks.command_lifecycle import run_positional_check_cli
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.git.commands.files import git_ls_files
from di_effect_tooling.repo.paths.strings import relative_posix_path_or_empty
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_for_tool,
)
from di_effect_tooling.repo.env.paths import TOOLS_ENV_EXAMPLE_REL
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_COMPOSE_REL
from di_effect_tooling.repo.tool_stack.defaults import TEMPORAL_COMPOSE_REL
from di_effect_tooling.repo.tool_stack.defaults import (
    TEMPORAL_PYTHON_SDK_REQUIREMENT,
)

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Temporal runtime governance'
CHECK_USAGE = build_command_plane_tool_text('repo.check.runtime.temporal.governance', '[PATH ...]')
CHECK_DESCRIPTION = (
    'Enforce Temporal-only runtime surfaces and block non-Temporal local-scheduler residue.'
)
_SCAN_SUFFIXES: Sequence[str] = ('.py', '.md', '.rst', '.yml', '.yaml', '.toml', '.txt')
_SCAN_PATHS_EXTRA: Sequence[str] = ('justfile',)
_SCAN_EXCLUDE_PREFIXES: Sequence[str] = (
    'var/',
    'openspec/changes/',
    '.git/',
    '.pixi/',
    '.venv/',
    '__pycache__/',
)
_SCAN_EXCLUDE_PATHS: Sequence[str] = (
    'docs/_generated/quality_tooling_inventory.md',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/temporal/governance.py',
)
_FORBIDDEN_FILES: Sequence[str] = (
    'docs/api/_autosummary/di_effect_tooling.repo.temporal_runtime.tctl.rst',
)
_FORBIDDEN_TOKENS: Sequence[str] = (
    'run_local_scheduler',
    'manage_local_scheduler',
    'install_local_scheduler_startup',
    'schedule_autonomous_evolve',
    'apscheduler',
    'remain_on_apscheduler',
    'T1_shadow',
    'build_tctl_exec_command',
    'looks_like_missing_tctl',
    'tctl_unavailable',
    'temporal_runtime.tctl',
)
_TOKEN_ALLOWLIST: Dict[str, Set[str]] = {}
_AUTONOMY_HEALTHCHECK_REQUIRED = build_command_plane_tool_text('repo.temporal.schedules', 'doctor')
_AUTONOMY_HEALTHCHECK_FORBIDDEN = 'manage_local_scheduler'
_TOOLING_PYPROJECT_PATH = 'packages/di-effect-tooling/pyproject.toml'
_DEV_REQUIREMENTS_PATH = '.config/requirements/requirements-dev.txt'
_DEV_REQUIREMENTS_LOCK_PATH = '.config/requirements/requirements-dev.lock'
_TEMPORAL_DEFAULTS_PATH = (
    'packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/defaults.py'
)
_TEMPORAL_COMMAND_REGISTRY_PATH = (
    'packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/'
    'extensions/temporal_runtime.json'
)
_REQUIRED_TEMPORAL_COMPOSE_IMAGES: Sequence[str] = (
    'temporalio/server:1.31.0',
    'temporalio/admin-tools:1.31.0',
    'temporalio/ui:2.49.1',
)
_REQUIRED_TEMPORAL_SERVER_COMPOSE_TOKENS: Sequence[str] = (
    'temporal-schema',
    'temporal-create-namespace',
    'temporal-admin-tools',
    'service_completed_successfully',
    'DYNAMIC_CONFIG_FILE_PATH',
    './temporal/dynamicconfig:/etc/temporal/config/dynamicconfig:ro',
    'setup-postgres',
    'create-namespace',
    'di-effect',
    'admin',
    'TEMPORAL_PYTHON_SDK_REQUIREMENT',
    'set -euo pipefail',
    'sleep infinity',
)
_FORBIDDEN_TEMPORAL_VERSION_TOKENS: Sequence[str] = (
    'temporalio/auto-setup',
    'temporalio/auto-setup:1.29.4',
    'temporalio/auto-setup:1.29.6',
    'temporalio/ui:2.48.1',
    'temporalio>=1.8,<2',
    'temporal tctl',
    './temporal/scripts:/scripts:ro',
    '/scripts/setup-postgres.sh',
    '/scripts/create-namespace.sh',
)
_REQUIRED_TEMPORAL_SUPPORT_FILE_TOKENS: Dict[str, Sequence[str]] = {
    'tools/autonomy/temporal/dynamicconfig/development-sql.yaml': (
        'system.forceSearchAttributesCacheRefreshOnRead',
    ),
    TOOLS_ENV_EXAMPLE_REL: (f'TEMPORAL_PYTHON_SDK_REQUIREMENT={TEMPORAL_PYTHON_SDK_REQUIREMENT}',),
    _TEMPORAL_DEFAULTS_PATH: (
        f"TEMPORAL_PYTHON_SDK_REQUIREMENT = '{TEMPORAL_PYTHON_SDK_REQUIREMENT}'",
    ),
    'tools/autonomy/Dockerfile': (
        'FROM temporalio/admin-tools:1.31.0 AS temporal-admin-tools',
        '/usr/local/bin/temporal-sql-tool',
        '/etc/temporal/schema',
    ),
    ('packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/admin/__main__.py'): (
        'setup-postgres',
        'create-namespace',
        'setup_postgres_from_env',
        'create_namespace_from_env',
    ),
    ('packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/admin/commands.py'): (
        'temporal-sql-tool',
        'update-schema',
        'temporal_visibility',
        'operator',
        'namespace',
        'create',
        '--retention',
    ),
}
_REQUIRED_TEMPORAL_COMMAND_TOKENS: Dict[str, Sequence[str]] = {
    ('packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/__main__.py'): (
        'AUTONOMY_TEMPORAL_RUNTIME_REPORT_JSON',
        'AUTONOMY_TEMPORAL_RUNTIME_FACTS_JSONL',
        'report_path_option',
        'events_path_option',
        'probe_workflow_status',
        'max_timed_out_workflows',
        "'event': 'temporal.runtime'",
    ),
    (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/'
        'schedules/__main__.py'
    ): (
        'normalize_job_names',
        'AUTONOMY_TEMPORAL_SCHEDULES_REPORT_JSON',
        'AUTONOMY_TEMPORAL_RUNTIME_FACTS_JSONL',
        'report_path_option',
        'events_path_option',
        'temporal_jobs_option',
        'require_present',
        'require_active',
        "'event': 'temporal.schedules'",
    ),
    ('packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/worker/__main__.py'): (
        'TEMPORAL_AUTONOMY_TASK_QUEUE',
        'AUTONOMY_TEMPORAL_WORKER_REPORT_JSON',
        'AUTONOMY_TEMPORAL_RUNTIME_FACTS_JSONL',
        'report_path_option',
        'events_path_option',
        'heartbeat_path',
        "'event': 'temporal.worker'",
    ),
    (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/'
        'governance_cycle/__main__.py'
    ): (
        'AUTONOMY_TEMPORAL_CYCLE_REPORT_JSON',
        'AUTONOMY_TEMPORAL_RUNTIME_FACTS_JSONL',
        'report_path_option',
        'events_path_option',
        'normalize_token',
        'dry_run',
        "'event': 'temporal.cycle'",
    ),
    'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/contract.py': (
        'report_path_option',
        'events_path_option',
        'temporal_jobs_option',
    ),
    ('packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/admin/commands.py'): (
        'temporal-sql-tool',
        'update-schema',
        'evaluate_namespace_policy',
        'TEMPORAL_ADMIN_TOOLS_SERVICE',
        'operator',
        'namespace',
        'create',
        '--retention',
    ),
    'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/common.py': (
        'write_json_document',
        'append_jsonl_mapping',
        'repo_root',
    ),
    (
        'packages/di-effect-orchestration/src/di_effect_orchestration/workers/temporal/'
        'scheduling/payloads/rendering.py'
    ): (
        'build_schedule_payload',
        'build_schedule_memo',
        'build_static_summary',
    ),
}
_REQUIRED_TEMPORAL_COMMAND_REGISTRY_BINDINGS: Dict[str, str] = {
    'repo.temporal.runtime': 'di_effect_tooling.repo.temporal_runtime.__main__',
    'repo.temporal.admin': 'di_effect_tooling.repo.temporal_runtime.admin.__main__',
    'repo.temporal.schedules': 'di_effect_tooling.repo.temporal_runtime.schedules.__main__',
    'repo.temporal.worker': 'di_effect_tooling.repo.temporal_runtime.worker.__main__',
    'repo.temporal.cycle': 'di_effect_tooling.repo.temporal_runtime.governance_cycle.__main__',
}
_TEMPORAL_SURFACE_ROOTS: Sequence[str] = (
    'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime',
    'packages/di-effect-orchestration/src/di_effect_orchestration/workers/temporal',
    'packages/di-effect-governance/src/di_effect_governance/runtime/temporal',
)
_CANONICAL_TEMPORAL_MAIN_DECLARATION = 'main = typer_app_main(app)'
_FORBIDDEN_TEMPORAL_DOC_MODULES: Dict[str, Sequence[str]] = {
    'docs/api/_autosummary/di_effect_tooling.repo.temporal_runtime.rst': ('tctl',),
}
_FORBIDDEN_TOKEN_PAIRS = tuple((token.lower(), token) for token in _FORBIDDEN_TOKENS)

# ============================================================================
# Private Helpers
# ============================================================================


class _TextCache:
    """Share file text reads across full Temporal governance passes."""

    def __init__(self) -> None:
        self._texts: Dict[Path, Tuple[str, List[str]]] = {}

    def text_for(self, path: Path) -> str:
        return self._cached_text_lines(path)[0]

    def lines_for(self, path: Path) -> List[str]:
        return self._cached_text_lines(path)[1]

    def _cached_text_lines(self, path: Path) -> Tuple[str, List[str]]:
        key = _resolved_path(path)
        if key not in self._texts:
            self._texts[key] = read_text_lines(path, encoding='utf-8')
        return self._texts[key]


def _resolved_path(path: Path) -> Path:
    try:
        return path.resolve()
    except OSError:
        return path


def _should_skip_path(rel: str) -> bool:
    if not rel:
        return True
    if rel in _SCAN_EXCLUDE_PATHS:
        return True
    return rel.startswith(tuple(_SCAN_EXCLUDE_PREFIXES))


def _iter_scan_paths(root: Path) -> List[Path]:
    return _iter_requested_scan_paths(root, None)


def _iter_default_scan_paths(root: Path) -> Optional[List[Path]]:
    if not (root / '.git').exists():
        return None
    tracked_paths = git_ls_files(
        root,
        ['.'],
        include_untracked=True,
        suffixes=tuple(_SCAN_SUFFIXES),
    )
    if tracked_paths is None:
        return None
    found: Dict[str, Path] = {}
    for path in tracked_paths:
        if not path.exists():
            continue
        rel = relative_posix_path_or_empty(root, path)
        if _should_skip_path(rel):
            continue
        found.setdefault(rel, path)
    for raw in _SCAN_PATHS_EXTRA:
        candidate = root / raw
        rel = relative_posix_path_or_empty(root, candidate)
        if candidate.exists() and candidate.is_file() and rel and not _should_skip_path(rel):
            found.setdefault(rel, candidate)
    return [found[key] for key in sorted(found)]


def _iter_requested_scan_paths(root: Path, requested_paths: Optional[Sequence[Path]]) -> List[Path]:  # noqa: C901
    found: Dict[str, Path] = {}
    if not requested_paths:
        default_paths = _iter_default_scan_paths(root)
        if default_paths is not None:
            return default_paths
        for path in iter_repo_paths_by_suffix(root, suffixes=tuple(_SCAN_SUFFIXES)):
            rel = relative_posix_path_or_empty(root, path)
            if _should_skip_path(rel):
                continue
            found.setdefault(rel, path)
    else:
        suffixes = tuple(_SCAN_SUFFIXES)
        for raw in requested_paths:
            candidate = raw if raw.is_absolute() else (root / raw)
            if not candidate.exists():
                continue
            if candidate.is_file():
                rel = relative_posix_path_or_empty(root, candidate)
                if candidate.suffix.lower() in suffixes and rel and not _should_skip_path(rel):
                    found.setdefault(rel, candidate)
                continue
            for path in iter_repo_paths_by_suffix(root, paths=[candidate], suffixes=suffixes):
                rel = relative_posix_path_or_empty(root, path)
                if _should_skip_path(rel):
                    continue
                found.setdefault(rel, path)
    for raw in _SCAN_PATHS_EXTRA:
        candidate = root / raw
        if candidate.exists() and candidate.is_file():
            rel = relative_posix_path_or_empty(root, candidate)
            if rel and not _should_skip_path(rel):
                found.setdefault(rel, candidate)
    return [found[key] for key in sorted(found)]


def _check_forbidden_files(root: Path) -> List[str]:
    issues: List[str] = []
    for rel in _FORBIDDEN_FILES:
        if (root / rel).exists():
            issues.append(f'forbidden_file_present: {rel}')
    return issues


def _check_forbidden_tokens(
    root: Path,
    paths: Optional[Sequence[Path]] = None,
    *,
    text_cache: _TextCache,
) -> List[str]:
    issues: List[str] = []
    for path in _iter_requested_scan_paths(root, paths):
        rel = relative_posix_path_or_empty(root, path)
        text = text_cache.text_for(path)
        lowered = text.lower()
        for lowered_token, original_token in _FORBIDDEN_TOKEN_PAIRS:
            if lowered_token not in lowered:
                continue
            allowed = _TOKEN_ALLOWLIST.get(original_token, set())
            if rel in allowed:
                continue
            issues.append(f'forbidden_token:{original_token}:{rel}')
    return issues


def _check_autonomy_compose_healthcheck(root: Path, *, text_cache: _TextCache) -> List[str]:
    path = root / AUTONOMY_COMPOSE_REL
    if not path.exists():
        return [f'missing_file: {AUTONOMY_COMPOSE_REL}']
    text = text_cache.text_for(path)
    issues: List[str] = []
    if _AUTONOMY_HEALTHCHECK_REQUIRED not in text:
        issues.append('runtime_healthcheck_not_temporal_doctor')
    if _AUTONOMY_HEALTHCHECK_FORBIDDEN in text:
        issues.append('runtime_healthcheck_references_removed_scheduler_manager')
    return issues


def _check_dependencies(root: Path, *, text_cache: _TextCache) -> List[str]:
    issues: List[str] = []
    for rel in (
        _TOOLING_PYPROJECT_PATH,
        _DEV_REQUIREMENTS_PATH,
        _DEV_REQUIREMENTS_LOCK_PATH,
    ):
        path = root / rel
        if not path.exists():
            issues.append(f'missing_file: {rel}')
            continue
        text = text_cache.text_for(path)
        if 'apscheduler' in text.lower():
            issues.append(f'forbidden_dependency_token:apscheduler:{rel}')
    return issues


def _check_temporal_version_policy(root: Path, *, text_cache: _TextCache) -> List[str]:
    issues: List[str] = []
    compose_path = root / TEMPORAL_COMPOSE_REL
    if not compose_path.exists():
        return [f'missing_file: {TEMPORAL_COMPOSE_REL}']
    compose_text = text_cache.text_for(compose_path)
    issues.extend(_check_temporal_compose_version_policy(compose_text))

    issues.extend(_check_forbidden_temporal_version_tokens(TEMPORAL_COMPOSE_REL, compose_text))
    issues.extend(_check_temporal_support_file_policy(root, text_cache=text_cache))
    return issues


def _check_temporal_compose_version_policy(compose_text: str) -> List[str]:
    issues: List[str] = []
    for image in _REQUIRED_TEMPORAL_COMPOSE_IMAGES:
        if image not in compose_text:
            issues.append(f'temporal_image_policy_mismatch:{image}:{TEMPORAL_COMPOSE_REL}')
    for token in _REQUIRED_TEMPORAL_SERVER_COMPOSE_TOKENS:
        if token not in compose_text:
            issues.append(f'temporal_server_compose_policy_mismatch:{token}:{TEMPORAL_COMPOSE_REL}')
    if 'TEMPORAL_PYTHON_SDK_REQUIREMENT' not in compose_text:
        issues.append(
            'temporal_sdk_requirement_policy_mismatch:'
            f'{TEMPORAL_PYTHON_SDK_REQUIREMENT}:{TEMPORAL_COMPOSE_REL}'
        )
    return issues


def _check_forbidden_temporal_version_tokens(path: str, text: str) -> List[str]:
    return [
        f'forbidden_temporal_version_token:{token}:{path}'
        for token in _FORBIDDEN_TEMPORAL_VERSION_TOKENS
        if token in text
    ]


def _check_temporal_support_file_policy(root: Path, *, text_cache: _TextCache) -> List[str]:
    issues: List[str] = []
    for rel, tokens in _REQUIRED_TEMPORAL_SUPPORT_FILE_TOKENS.items():
        path = root / rel
        if not path.exists():
            issues.append(f'missing_file: {rel}')
            continue
        text = text_cache.text_for(path)
        for token in tokens:
            if token not in text:
                issues.append(f'temporal_support_file_policy_mismatch:{token}:{rel}')
    return issues


def _check_temporal_command_policy(root: Path, *, text_cache: _TextCache) -> List[str]:
    issues: List[str] = []
    for rel, tokens in _REQUIRED_TEMPORAL_COMMAND_TOKENS.items():
        path = root / rel
        if not path.exists():
            issues.append(f'missing_file: {rel}')
            continue
        text = text_cache.text_for(path)
        for token in tokens:
            if token not in text:
                issues.append(f'temporal_command_policy_mismatch:{token}:{rel}')
    issues.extend(_check_temporal_command_registry_policy(root))
    return issues


def _check_temporal_command_registry_policy(root: Path) -> List[str]:
    rel = _TEMPORAL_COMMAND_REGISTRY_PATH
    if not (root / rel).exists():
        return [f'missing_file: {rel}']
    issues: List[str] = []
    for tool_id, module in _REQUIRED_TEMPORAL_COMMAND_REGISTRY_BINDINGS.items():
        spec = resolve_command_plane_command_spec_for_tool(tool_id)
        if spec is None or spec.module != module:
            issues.append(f'temporal_command_policy_mismatch:{tool_id}:{rel}')
    return issues


def _check_temporal_surface_policy(root: Path, *, text_cache: _TextCache) -> List[str]:
    issues: List[str] = []
    for rel_root in _TEMPORAL_SURFACE_ROOTS:
        base = root / rel_root
        if not base.exists():
            continue
        for path in iter_repo_paths_by_suffix(base, suffixes=('.py',)):
            rel = relative_posix_path_or_empty(root, path)
            if not rel or '__pycache__/' in rel:
                continue
            lines = text_cache.lines_for(path)
            for lineno, line in enumerate(lines, start=1):
                stripped = line.strip()
                if stripped == '# Exports' or stripped.startswith('__all__'):
                    issues.append(f'temporal_surface_export_noise:{rel}:{lineno}')
                if stripped.startswith('from ') and ' import *' in stripped:
                    issues.append(f'temporal_surface_star_forwarding:{rel}:{lineno}')
                if _is_temporal_callable_alias(stripped):
                    issues.append(f'temporal_surface_callable_alias:{rel}:{lineno}')
    return issues


def _is_temporal_callable_alias(stripped: str) -> bool:
    if stripped.startswith('run = '):
        return True
    if not stripped.startswith('main = '):
        return False
    return stripped != _CANONICAL_TEMPORAL_MAIN_DECLARATION


def _check_temporal_docs_policy(root: Path, *, text_cache: _TextCache) -> List[str]:
    issues: List[str] = []
    for rel, modules in _FORBIDDEN_TEMPORAL_DOC_MODULES.items():
        path = root / rel
        if not path.exists():
            continue
        lines = text_cache.lines_for(path)
        for lineno, line in enumerate(lines, start=1):
            stripped = line.strip()
            for module in modules:
                if stripped == module:
                    issues.append(f'temporal_docs_forbidden_module:{module}:{rel}:{lineno}')
    return issues


def _collect_issues(root: Path, paths: Optional[Sequence[Path]] = None) -> List[str]:
    issues: List[str] = []
    text_cache = _TextCache()
    issues.extend(_check_forbidden_files(root))
    issues.extend(_check_forbidden_tokens(root, paths, text_cache=text_cache))
    issues.extend(_check_autonomy_compose_healthcheck(root, text_cache=text_cache))
    issues.extend(_check_dependencies(root, text_cache=text_cache))
    issues.extend(_check_temporal_version_policy(root, text_cache=text_cache))
    issues.extend(_check_temporal_command_policy(root, text_cache=text_cache))
    issues.extend(_check_temporal_surface_policy(root, text_cache=text_cache))
    issues.extend(_check_temporal_docs_policy(root, text_cache=text_cache))
    return issues


def _run(requested_path_tokens: Sequence[str]) -> int:
    root = repo_root()
    requested_paths = tuple(Path(token) for token in requested_path_tokens)
    issues = _collect_issues(root, requested_paths or None)
    return emit_issue_check_outcome(
        CHECK_TITLE,
        issues=issues,
        hint='keep Temporal-only runtime surfaces and block non-Temporal local-scheduler residue',
    )


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    return run_positional_check_cli(
        CHECK_TITLE,
        argv,
        usage=CHECK_USAGE,
        description=CHECK_DESCRIPTION,
        run_check=_run,
    )

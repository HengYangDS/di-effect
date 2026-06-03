"""CLI help contract lock check.

Responsibility: capture stable public command help semantics for CLI framework migration proof.
Usage: run via ``di-effect repo check cli help-contract`` before changing CLI framework adapters.
Boundary: command help contract extraction and lock comparison only; inventory discovery stays in
``di_effect_tooling.cli.metadata.inventory``.
"""

# ============================================================================
# Imports
# ============================================================================

import re
import shlex
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Annotated
from typing import Any
from typing import cast

from di_effect_stdlib.config.loaders.formats.json.load import load_json_document
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from di_effect_stdlib.runtime.parallel import available_cpu_count
from di_effect_tooling.cli.metadata.inventory.build import build_cli_inventory
from di_effect_tooling.cli.metadata.inventory.entry import CliEntry
from di_effect_tooling.cli.reporting.checks.report import emit_check_failure_report
from di_effect_tooling.cli.reporting.checks.report import emit_check_success
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.process.commands.argv import build_repo_local_di_effect_command
from di_effect_tooling.process.commands.execution.timed import run_timed_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.repo.runtime.arguments.access import namespace_bool
from di_effect_tooling.repo.runtime.arguments.access import namespace_optional_float
from di_effect_tooling.repo.runtime.arguments.access import namespace_str
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.checks.cli.smoke.execution import should_check_version
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_PUBLIC_ENTRYPOINT,
)
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.workflow.execution.support.parallel import map_ordered_tasks

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'CLI help contract'
DEFAULT_LOCK_PATH = Path('resources/locks/cli-help-contract.lock.json')
LOCK_VERSION = 1
DEFAULT_TIMEOUT_SECONDS = 10.0
PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.cli.help-contract')
OPTION_RE = re.compile(r'(?<![\w-])--[A-Za-z][A-Za-z0-9-]*')
SHORT_OPTION_RE = re.compile(r'(?<![\w-])-[A-Za-z](?![\w-])')
ANSI_RE = re.compile(r'\x1b\[[0-9;?]*[ -/]*[@-~]')
_EXPLICIT_OPTIONS = {
    'write': ('--write',),
    'lock_path': ('--lock-path',),
    'jobs': ('--jobs',),
    'timeout': ('--timeout',),
}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Validate the CLI help contract lock.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run_command(
    *,
    write: Annotated[
        bool,
        cyclopts.Parameter(
            name='--write',
            negative=False,
            help='Rewrite the tracked CLI help contract lock.',
            show_default=False,
        ),
    ] = False,
    lock_path: Annotated[
        str,
        cyclopts.Parameter(
            name='--lock-path',
            help='Tracked CLI help contract lock path.',
            show_default=True,
        ),
    ] = DEFAULT_LOCK_PATH.as_posix(),
    jobs: Annotated[
        int | None,
        cyclopts.Parameter(
            name='--jobs',
            help='Parallel worker count.',
            show_default=False,
        ),
    ] = None,
    timeout: Annotated[
        float,
        cyclopts.Parameter(
            name='--timeout',
            help='Timeout in seconds for each help command.',
            show_default=True,
        ),
    ] = DEFAULT_TIMEOUT_SECONDS,
    config_path: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config',
            help='Config file path (prefer TOML; JSON only for tool-native machine mappings).',
            show_default=False,
        ),
    ] = None,
    config_section: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config-section',
            help='Config section path (TOML tables; JSON key path only for compatibility).',
            show_default=False,
        ),
    ] = None,
    log_json: Annotated[
        bool,
        cyclopts.Parameter(
            name='--log-json',
            negative=False,
            help='Emit JSON logs.',
            show_default=False,
        ),
    ] = False,
) -> int:
    """Validate or rewrite the CLI help contract lock."""
    return run(prepare_cyclopts_callback_args(locals(), explicit_options=_EXPLICIT_OPTIONS))


# ============================================================================
# Public API
# ============================================================================


def build_help_contract(root: Path, *, jobs: int | None, timeout: float) -> dict[str, Any]:
    """Return the stable help contract payload for all public CLI inventory entries."""
    entries = build_cli_inventory(root)
    env = _help_env(root)
    resolved_jobs = _resolve_jobs(len(entries), jobs)
    rows = map_ordered_tasks(
        entries,
        runner=lambda entry: _help_contract_entry(entry, root=root, env=env, timeout=timeout),
        workers=resolved_jobs,
    )
    return {
        'version': LOCK_VERSION,
        'authority': 'packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json',
        'contract': 'public CLI help semantic contract for framework migration parity',
        'commands': rows,
    }


def extract_help_semantics(output: str) -> dict[str, Any]:
    """Extract stable option semantics from one help output string."""
    normalized = _normalize_output(output)
    return {
        'options': sorted(set(OPTION_RE.findall(normalized))),
        'short_options': sorted(set(SHORT_OPTION_RE.findall(normalized))),
        'version_flag': should_check_version(normalized),
    }


def compare_help_contracts(expected: object, actual: object) -> list[str]:
    """Return semantic differences between two help contract payloads."""
    if not isinstance(expected, Mapping) or not isinstance(actual, Mapping):
        return ['CLI help contract payload must be a JSON object.']
    expected_payload = cast(Mapping[str, object], expected)
    actual_payload = cast(Mapping[str, object], actual)
    expected_commands = _command_map(expected_payload.get('commands'))
    actual_commands = _command_map(actual_payload.get('commands'))
    issues: list[str] = []
    for command in sorted(set(expected_commands) - set(actual_commands)):
        issues.append(f'{command}: command missing from current CLI inventory')
    for command in sorted(set(actual_commands) - set(expected_commands)):
        issues.append(f'{command}: command missing from tracked help contract lock')
    for command in sorted(set(expected_commands) & set(actual_commands)):
        expected_row = expected_commands[command]
        actual_row = actual_commands[command]
        for field in ('source', 'help_exit_code', 'options', 'short_options', 'version_flag'):
            if expected_row.get(field) != actual_row.get(field):
                issues.append(f'{command}: {field} changed')
    return issues


def run(args: object) -> int:
    """Run the CLI help contract check from a prepared namespace."""
    return _run_help_contract_check(require_runtime_namespace(args))


# ============================================================================
# Private Helpers
# ============================================================================


def _run_help_contract_check(args: object) -> int:
    runtime_args = require_runtime_namespace(args)
    root = repo_root()
    contract = build_help_contract(
        root,
        jobs=_namespace_optional_int(runtime_args, 'jobs'),
        timeout=_namespace_timeout(runtime_args),
    )
    target = (
        root / namespace_str(runtime_args, 'lock_path', DEFAULT_LOCK_PATH.as_posix())
    ).resolve()
    if namespace_bool(runtime_args, 'write'):
        write_json_document(target, contract, indent=2, sort_keys=True, ensure_parent=True)
        emit_check_success(CHECK_TITLE, detail=f'wrote {target.relative_to(root).as_posix()}')
        return 0
    return _check_contract(target, contract)


def _namespace_optional_int(args: object, name: str) -> int | None:
    value = getattr(args, name, None)
    if value is None:
        return None
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    token = str(value).strip()
    return int(token) if token else None


def _namespace_timeout(args: object) -> float:
    value = namespace_optional_float(args, 'timeout')
    if value is None:
        return DEFAULT_TIMEOUT_SECONDS
    return value


def _check_contract(lock_path: Path, actual: dict[str, Any]) -> int:
    if not lock_path.exists():
        emit_check_failure_report(
            CHECK_TITLE,
            issues=[f'{lock_path.as_posix()} is missing; run with --write to create it.'],
            hint='Commit the generated lock before treating CLI framework help parity as proved.',
        )
        return 1
    try:
        expected = load_json_document(lock_path, encoding='utf-8')
    except (OSError, ValueError) as exc:
        emit_check_failure_report(
            CHECK_TITLE,
            issues=[f'{lock_path.as_posix()} could not be loaded: {exc}'],
        )
        return 1
    issues = compare_help_contracts(expected, actual)
    if issues:
        emit_check_failure_report(
            CHECK_TITLE,
            issues=issues,
            hint='Run di-effect repo check cli help-contract --write after intentional CLI help changes.',
        )
        return 1
    emit_check_success(CHECK_TITLE, detail=f'{len(actual["commands"])} command(s)')
    return 0


def _command_map(value: object) -> dict[str, dict[str, Any]]:
    if not isinstance(value, list):
        return {}
    rows: dict[str, dict[str, Any]] = {}
    for item in value:
        if not isinstance(item, Mapping):
            continue
        item_mapping = cast(Mapping[object, Any], item)
        row = {str(key): item_value for key, item_value in item_mapping.items()}
        command = str(row.get('command') or '').strip()
        if command:
            rows[command] = row
    return rows


def _help_contract_entry(
    entry: CliEntry,
    *,
    root: Path,
    env: dict[str, str],
    timeout: float,
) -> dict[str, Any]:
    argv = _command_to_help_argv(entry.command, root)
    code = 2
    output = ''
    if argv:
        result = run_timed_command(argv, cwd=root, env=env, timeout=timeout)
        code = command_exit_code(result)
        output = result.stdout + result.stderr
    semantics = extract_help_semantics(output)
    return {
        'command': entry.command,
        'source': entry.source,
        'help_exit_code': code,
        **semantics,
    }


def _command_to_help_argv(command: str, root: Path) -> list[str]:
    tokens = shlex.split(command.strip())
    if not tokens:
        return []
    if tokens[0] == COMMAND_PLANE_PUBLIC_ENTRYPOINT:
        return [*build_repo_local_di_effect_command(root, *tokens[1:]), '--help']
    if tokens[0] == 'python':
        tokens[0] = sys.executable
    return [*tokens, '--help']


def _help_env(root: Path) -> dict[str, str]:
    env = apply_pythonpath(root=root)
    env.update(
        {
            'COLUMNS': '120',
            'CLICOLOR': '0',
            'NO_COLOR': '1',
            'PY_COLORS': '0',
            'TERM': 'dumb',
        }
    )
    return env


def _normalize_output(output: str) -> str:
    return ANSI_RE.sub('', output or '').replace('\r\n', '\n')


def _resolve_jobs(entry_count: int, requested: int | None) -> int:
    if entry_count <= 0:
        return 1
    if requested is not None:
        return max(1, min(requested, entry_count))
    return min(entry_count, max(1, available_cpu_count(fallback=4) - 1), 8)


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)

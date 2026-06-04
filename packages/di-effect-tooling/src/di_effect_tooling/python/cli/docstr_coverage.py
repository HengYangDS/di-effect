"""Package-owned CLI surface for docstr-coverage.

Responsibility: expose the canonical docstr-coverage CLI and execute scoped runs.
Usage: invoke via `di-effect repo check quality docstr-coverage`.
Boundary: CLI binding, command execution, and scoped cache logic only.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
import tempfile
from collections.abc import Iterator
from collections.abc import Sequence
from contextlib import contextmanager
from functools import partial
from pathlib import Path
from typing import Annotated

import di_effect_tooling.repo.python.targets as python_targets
from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.text import open_text
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_check
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import run_cyclopts_prepared_command
from di_effect_tooling.lint.gate_policy import PYTHON_QUALITY_DOCSTRING_COVERAGE_TARGET_DIRS
from di_effect_tooling.lint.gate_policy import PYTHON_QUALITY_DOCSTRING_TARGET_DIRS
from di_effect_tooling.lint.paths.python import DOCSTR_COVERAGE_CONFIG
from di_effect_tooling.process.commands.discovery import find_executable
from di_effect_tooling.process.commands.discovery import require_executable
from di_effect_tooling.process.commands.discovery import resolve_config_path
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.repo.env.files import merge_process_env
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.repo.python.target_files import apply_scoped_target_paths
from di_effect_tooling.repo.python.target_files import merge_scoped_target_paths
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.workflow.caching.scoped_batch_cache import compute_file_fingerprint
from di_effect_tooling.workflow.caching.scoped_batch_cache import compute_target_cache_key
from di_effect_tooling.workflow.execution.support.steps import run_labeled_command

# ============================================================================
# Types and Constants
# ============================================================================

CACHE_ENV = 'DI_EFFECT_DOCSTR_COVERAGE_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_DOCSTR_COVERAGE_CACHE_PATH'
CACHE_VERSION = 2
DEFAULT_CACHE_PATH = Path('var/cache/quality/docstr-coverage.json')
DEFAULT_CONFIG = DOCSTR_COVERAGE_CONFIG
DEFAULT_OUTPUT = Path('var/reports/quality/docstr-coverage.txt')
PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.quality.docstr-coverage')
_EXPLICIT_OPTIONS = {
    'config': ('--docstr-config',),
    'explain_policy': ('--explain-policy',),
    'output': ('--output', '-o'),
    'targets_file': ('--targets-file',),
}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Run docstr-coverage with repo defaults.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def command(
    *paths: Annotated[
        Path,
        cyclopts.Parameter(
            name='PATHS',
            help='Paths to scan (overrides config paths).',
        ),
    ],
    targets_file: Annotated[
        Path | None,
        cyclopts.Parameter(
            name='--targets-file',
            help='File containing newline-delimited target paths.',
            show_default=False,
        ),
    ] = None,
    config: Annotated[
        Path,
        cyclopts.Parameter(
            name='--docstr-config',
            help='docstr-coverage config path.',
            show_default=False,
        ),
    ] = DEFAULT_CONFIG,
    output: Annotated[
        Path | None,
        cyclopts.Parameter(
            name=('--output', '-o'),
            help='Output report path (stdout is captured to this file).',
            show_default=False,
        ),
    ] = DEFAULT_OUTPUT,
    explain_policy: Annotated[
        bool,
        cyclopts.Parameter(
            name='--explain-policy',
            negative=False,
            help='Print the repository docstring coverage policy and exit.',
            show_default=False,
        ),
    ] = False,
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
    """Run docstr-coverage with repo defaults."""
    return run_cyclopts_prepared_command(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
        runner=run,
        post_prepare=partial(
            apply_scoped_target_paths,
            merge_target_paths=merge_scoped_target_paths,
        ),
        ignore=('paths',),
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Execute one prepared docstr-coverage payload."""
    root = repo_root()
    if bool(getattr(args, 'explain_policy', False)):
        return _emit_policy_explanation(root, args)
    config_file = resolve_config_path(getattr(args, 'config', DEFAULT_CONFIG), root=root)
    if not config_file:
        return 1

    paths = list(getattr(args, 'paths', None) or [])
    target_error = _target_validation_error(root, paths)
    if target_error:
        emit_check_error('Docstring coverage', reason=target_error)
        return 2
    output_path = _resolve_output_path(getattr(args, 'output', None))
    cache_paths = _resolve_cache_paths(config_file, paths, root)
    return run_fingerprint_check(
        title='Docstring coverage',
        root=root,
        cache_env=CACHE_ENV,
        cache_path_env=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
        cache_version=CACHE_VERSION,
        cache_key=_cache_key(config_file, cache_paths),
        fingerprint_provider=lambda: _compute_fingerprint(config_file, cache_paths, root),
        run_check=lambda _cache_state: _run_docstr_coverage_miss(
            root,
            config_file,
            paths,
            output_path,
        ),
        cache_hit_predicate=lambda _cache_state: _cache_hit_has_output(output_path),
        emit_skip=lambda _title, **_kwargs: _emit_cache_hit(root, output_path),
        value=None if cache_paths else False,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _build_env() -> dict:
    return merge_process_env(
        defaults={
            'PYTHONIOENCODING': 'utf-8',
            'PYTHONUTF8': '1',
        }
    )


def _emit_policy_explanation(root: Path, args: object) -> int:
    emit_line('Docstring coverage policy')
    emit_line('Command: di-effect repo check quality docstr-coverage')
    emit_line(
        'Coverage scope (python_quality.docstring_coverage_target_dirs): '
        + _format_targets(PYTHON_QUALITY_DOCSTRING_COVERAGE_TARGET_DIRS)
    )
    emit_line(
        'Signature scope (python_quality.docstring_target_dirs): '
        + _format_targets(PYTHON_QUALITY_DOCSTRING_TARGET_DIRS)
    )
    emit_line(
        'Config: '
        + _format_policy_path(root, Path(getattr(args, 'config', DEFAULT_CONFIG) or DEFAULT_CONFIG))
    )
    output_value = getattr(args, 'output', DEFAULT_OUTPUT)
    emit_line(
        'Output: ' + (_format_policy_path(root, Path(output_value)) if output_value else '<stdout>')
    )
    emit_line('Rule: docstr-coverage measures public API docstring presence.')
    emit_line(
        'Rule: it does not validate signature, Args/Returns/Yields/Raises, or prose length; '
        'pydoclint owns those contract checks.'
    )
    emit_line(
        'Guard: selected targets outside docstring coverage scope fail before docstr-coverage runs.'
    )
    return 0


def _format_targets(targets: Sequence[str]) -> str:
    return ', '.join(targets) if targets else '<empty>'


def _format_policy_path(root: Path, path: Path) -> str:
    return format_path(path if path.is_absolute() else root / path, root)


def _target_validation_error(root: Path, paths: list[Path]) -> str:
    invalid_targets = [
        normalized
        for normalized in [_normalize_target(root, path) for path in paths]
        if not _target_in_docstring_coverage_scope(normalized)
    ]
    if not invalid_targets:
        return ''
    return (
        'docstring coverage targets outside configured coverage scope '
        '(python_quality.docstring_coverage_target_dirs): {}'.format(', '.join(invalid_targets))
    )


def _target_in_docstring_coverage_scope(target: str) -> bool:
    return any(
        target == scope or target.startswith(scope.rstrip('/') + '/')
        for scope in PYTHON_QUALITY_DOCSTRING_COVERAGE_TARGET_DIRS
    )


def _normalize_target(root: Path, path: Path) -> str:
    candidate = path
    if candidate.is_absolute():
        try:
            candidate = candidate.resolve().relative_to(root.resolve())
        except (OSError, RuntimeError, ValueError):
            return candidate.as_posix()
    normalized = candidate.as_posix()
    while normalized.startswith('./'):
        normalized = normalized[2:]
    return normalized


def _resolve_output_path(output: Path | None) -> Path | None:
    return ensure_output_file(output) if output else None


def _default_output_path(root: Path) -> Path:
    path = DEFAULT_OUTPUT if DEFAULT_OUTPUT.is_absolute() else root / DEFAULT_OUTPUT
    return ensure_output_file(path)


def _run_docstr_coverage_miss(
    root: Path,
    config_file: Path,
    paths: list[Path],
    output_path: Path | None,
) -> int:
    command = _resolve_docstr_coverage_command()
    if not command:
        return 1
    return _run_docstr_coverage(
        root,
        command,
        config_file,
        paths,
        output_path,
        env=_build_env(),
    )


def _cache_hit_has_output(output_path: Path | None) -> bool:
    return output_path is None or output_path.exists()


def _emit_cache_hit(root: Path, output_path: Path | None) -> None:
    emit_check_skip('Docstring coverage', reason='cache hit')
    if output_path is not None:
        emit_line(f'Output: {format_path(output_path, root)}')


def _run_docstr_coverage(
    root: Path,
    command: str,
    config_file: Path,
    paths: list[Path],
    output_path: Path | None,
    *,
    env: dict,
) -> int:
    with _resolve_command_config(config_file, paths=paths or None) as command_config:
        args_list = [command, '--config', str(command_config)]
        if paths:
            args_list.extend(str(path) for path in paths)
        if output_path is None:
            return run_labeled_command('Running docstr-coverage', args_list, cwd=root, env=env)
        with open_text(output_path, mode='w', encoding='utf-8', newline='\n') as handle:
            result = _run_with_stdout(args_list, env=env, cwd=root, handle=handle)
        emit_line(f'Output: {format_path(output_path, root)}')
        return result


@contextmanager
def _resolve_command_config(config_file: Path, *, paths: list[Path] | None) -> Iterator[Path]:
    if not paths:
        yield config_file
        return

    with tempfile.TemporaryDirectory(prefix='di-docstr-coverage-') as temp_dir_raw:
        scoped_config = Path(temp_dir_raw) / config_file.name
        write_text_path(
            scoped_config,
            _strip_top_level_paths_block(read_text(config_file, encoding='utf-8')),
            encoding='utf-8',
        )
        yield scoped_config


def _strip_top_level_paths_block(raw: str) -> str:
    output: list[str] = []
    skipping_paths = False
    for line in raw.splitlines(keepends=True):
        stripped = line.lstrip()
        indent = len(line) - len(stripped)
        if not skipping_paths and indent == 0 and stripped.startswith('paths:'):
            skipping_paths = True
            continue
        if skipping_paths:
            if not stripped.strip() or stripped.startswith(('#', '-')) or indent > 0:
                continue
            skipping_paths = False
        output.append(line)
    return ''.join(output)


def _run_with_stdout(command: list[str], *, env: dict, cwd: Path, handle: object) -> int:
    return command_exit_code(run_command(command, cwd=cwd, env=env, stdout=handle))


def _resolve_docstr_coverage_command() -> str | None:
    resolved = find_executable('docstr-coverage')
    if resolved:
        return resolved
    executable_dir = Path(sys.executable).resolve().parent
    for candidate_name in ('docstr-coverage.exe', 'docstr-coverage', 'docstr-coverage.cmd'):
        candidate = executable_dir / candidate_name
        if candidate.is_file():
            return str(candidate)
    return require_executable(
        'docstr-coverage',
        install_hint='Install docstr-coverage first.',
    )


def _cache_key(config_file: Path, paths: list[Path] | None = None) -> str:
    config_key = config_file.resolve().as_posix()
    if not paths:
        return config_key
    return f'{config_key}::{compute_target_cache_key([str(path) for path in paths])}'


def _resolve_cache_paths(config_file: Path, paths: list[Path], root: Path) -> list[Path]:
    if paths:
        return list(paths)
    _ = root
    return _load_config_paths(config_file)


def _load_config_paths(config_file: Path) -> list[Path]:
    try:
        import yaml
    except ImportError:
        return []
    try:
        payload = yaml.safe_load(read_text(config_file, encoding='utf-8'))
    except (OSError, TypeError, ValueError, yaml.YAMLError):
        return []
    if not isinstance(payload, dict):
        return []
    raw_paths = payload.get('paths')
    if isinstance(raw_paths, str):
        return _path_list_from_strings([raw_paths])
    if isinstance(raw_paths, list):
        return _path_list_from_strings(raw_paths)
    return []


def _path_list_from_strings(values: list[object]) -> list[Path]:
    paths: list[Path] = []
    seen = set()
    for raw in values:
        if not isinstance(raw, str):
            continue
        token = raw.strip()
        if not token or token in seen:
            continue
        seen.add(token)
        paths.append(Path(token))
    return paths


def _compute_fingerprint(
    config_file: Path,
    paths: list[Path] | None,
    root: Path,
) -> str | None:
    target_paths = _resolve_fingerprint_targets(root, paths or [])
    if not target_paths:
        return None
    return compute_file_fingerprint(
        root,
        target_paths,
        static_paths=[config_file, Path(__file__)],
    )


def _resolve_fingerprint_targets(root: Path, paths: list[Path]) -> list[str]:
    return python_targets.resolve_python_targets(root, paths, expand_directories=True)


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)

"""Strict quality audits CLI.

Responsibility: run repository strict-quality lint lanes from policy-backed configuration.
Usage: invoke via ``di-effect repo check quality strict-audits`` or direct module execution.
Boundary: command orchestration only; individual tools own diagnostics and fixes.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from time import perf_counter
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

import di_effect_tooling.docs.quality.strict.cache as strict_audit_cache
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.cache import CACHE_PATH_OPTION
from di_effect_tooling.cli.runtime_support.cache import cache_option
from di_effect_tooling.cli.runtime_support.command import build_single_command_entrypoint
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.docs.quality.strict.modes.mdformat import run_strict_mdformat_check
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_AUDIT_MODES
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_MARKDOWN_SCOPE
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_MARKDOWNLINT_CONFIG
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_MDFORMAT_CONFIG
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_CONFIG
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_SCOPE
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_VALE_CONFIG
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_VALE_SCOPE
from di_effect_tooling.process.commands.discovery import resolve_npx_command
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.repo.policy.checks.quality.markdown_lint import MARKDOWN_LINT_NPX_PACKAGE
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.workflow.execution.support.parallel import map_ordered_tasks

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULTS = RuntimeNamespace(
    mode=None,
    refresh_baselines=False,
    continue_on_failure=False,
    ruff_config=str(QUALITY_STRICT_RUFF_CONFIG),
    markdownlint_config=str(QUALITY_STRICT_MARKDOWNLINT_CONFIG),
    mdformat_config=str(QUALITY_STRICT_MDFORMAT_CONFIG),
    vale_config=str(QUALITY_STRICT_VALE_CONFIG),
    cache=None,
    cache_path=None,
)

# ============================================================================
# CLI
# ============================================================================

MODE_OPTION = typer.Option(
    DEFAULTS.mode,
    '--mode',
    help='Strict audit mode to run. Repeat for multiple modes.',
)

# ============================================================================
# Public API
# ============================================================================


def command(
    ctx: typer.Context,
    mode: Optional[List[str]] = MODE_OPTION,
    refresh_baselines: bool = typer.Option(
        DEFAULTS.refresh_baselines,
        '--refresh-baselines',
        help='Reserved explicit flag for baseline refresh workflows.',
    ),
    continue_on_failure: bool = typer.Option(
        DEFAULTS.continue_on_failure,
        '--continue-on-failure/--fail-fast',
        help='Run remaining modes after one strict audit fails.',
    ),
    ruff_config: str = typer.Option(DEFAULTS.ruff_config, '--ruff-config'),
    markdownlint_config: str = typer.Option(
        DEFAULTS.markdownlint_config,
        '--markdownlint-config',
    ),
    mdformat_config: str = typer.Option(DEFAULTS.mdformat_config, '--mdformat-config'),
    vale_config: str = typer.Option(DEFAULTS.vale_config, '--vale-config'),
    cache: Optional[bool] = cache_option(
        'Use cached strict-audit results when inputs are unchanged.',
    ),
    cache_path: Optional[str] = CACHE_PATH_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run strict quality audits."""
    return run_local_prepared_command(
        locals(),
        runner=run_strict_audits,
        script_path=_entrypoint_script_path(),
    )


def run_strict_audits(args: object, *, root: Optional[Path] = None) -> int:
    """Run selected strict audit commands."""
    root_path = Path(root).resolve() if root is not None else repo_root()
    modes = _selected_modes(getattr(args, 'mode', None))
    cache_enabled = strict_audit_cache.resolve_strict_audit_cache_enabled(
        getattr(args, 'cache', None)
    )
    cache_path = (
        strict_audit_cache.resolve_strict_audit_cache_path(
            root_path,
            getattr(args, 'cache_path', None),
        )
        if cache_enabled
        else None
    )
    cache_entries = (
        strict_audit_cache.load_strict_audit_cache(cache_path) if cache_enabled else None
    )
    cache_key = strict_audit_cache.cache_key(modes)
    refresh_baselines = bool(getattr(args, 'refresh_baselines', False))
    rows = []
    if refresh_baselines:
        emit_line('Strict audit baseline refresh is explicit; running audits before refresh.')
    pending_modes = []
    for mode in modes:
        if (
            cache_enabled
            and not refresh_baselines
            and _mode_cache_hit(
                cache_entries,
                root=root_path,
                args=args,
                mode=mode,
            )
        ):
            rows.append({'mode': mode, 'exit_code': 0, 'reason': 'cache hit'})
            continue
        pending_modes.append(mode)

    executed_rows = map_ordered_tasks(
        pending_modes,
        runner=lambda mode: _run_mode_row(mode, args=args, root=root_path),
        workers=_strict_audit_workers(len(pending_modes)),
    )
    rows.extend(executed_rows)
    exit_code = _strict_audit_exit_code(rows)
    if cache_enabled:
        for row in executed_rows:
            if int(row.get('exit_code') or 0) != 0:
                continue
            _update_mode_cache(
                cache_path=cache_path,
                cache_entries=cache_entries,
                root=root_path,
                args=args,
                mode=str(row.get('mode') or ''),
            )
    _emit_summary(rows)
    if cache_enabled and exit_code == 0 and executed_rows:
        strict_audit_cache.update_strict_audit_cache(
            cache_path=cache_path,
            cache_entries=cache_entries,
            key=cache_key,
            fingerprint=_cache_fingerprint(root_path, args=args, modes=modes),
            extra=_cache_extra(root_path, args=args, modes=modes),
        )
    return exit_code


# ============================================================================
# Private Helpers
# ============================================================================


def _selected_modes(raw: object) -> List[str]:
    values = raw if isinstance(raw, list) else [raw] if raw else list(QUALITY_STRICT_AUDIT_MODES)
    selected: List[str] = []
    for value in values:
        for token in str(value or '').split(','):
            normalized = token.strip().lower()
            if normalized and normalized not in selected:
                selected.append(normalized)
    return selected


def _cache_fingerprint(root: Path, *, args: object, modes: Sequence[str]) -> Optional[str]:
    """Return the strict-audit cache fingerprint for current runtime inputs."""
    return strict_audit_cache.compute_fingerprint(
        root,
        modes=modes,
        ruff_config=str(getattr(args, 'ruff_config', QUALITY_STRICT_RUFF_CONFIG)),
        markdownlint_config=str(
            getattr(args, 'markdownlint_config', QUALITY_STRICT_MARKDOWNLINT_CONFIG)
        ),
        mdformat_config=str(getattr(args, 'mdformat_config', QUALITY_STRICT_MDFORMAT_CONFIG)),
        vale_config=str(getattr(args, 'vale_config', QUALITY_STRICT_VALE_CONFIG)),
    )


def _cache_repo_state(root: Path, *, args: object, modes: Sequence[str]) -> Optional[dict]:
    """Return the strict-audit repo-state cache summary for current runtime inputs."""
    return strict_audit_cache.compute_repo_state(
        root,
        modes=modes,
        ruff_config=str(getattr(args, 'ruff_config', QUALITY_STRICT_RUFF_CONFIG)),
        markdownlint_config=str(
            getattr(args, 'markdownlint_config', QUALITY_STRICT_MARKDOWNLINT_CONFIG)
        ),
        mdformat_config=str(getattr(args, 'mdformat_config', QUALITY_STRICT_MDFORMAT_CONFIG)),
        vale_config=str(getattr(args, 'vale_config', QUALITY_STRICT_VALE_CONFIG)),
    )


def _cache_extra(root: Path, *, args: object, modes: Sequence[str]) -> dict:
    repo_state = _cache_repo_state(root, args=args, modes=modes)
    return {} if repo_state is None else {'repo_state': repo_state}


def _mode_cache_hit(
    cache_entries: Optional[dict],
    *,
    root: Path,
    args: object,
    mode: str,
) -> bool:
    """Return whether one strict audit mode has a fresh clean cache entry."""
    key = strict_audit_cache.cache_key([mode])
    repo_state = _cache_repo_state(root, args=args, modes=[mode])
    cached = (cache_entries or {}).get(key)
    if (
        isinstance(cached, dict)
        and repo_state is not None
        and cached.get('repo_state') == repo_state
    ):
        return True
    fingerprint = _cache_fingerprint(root, args=args, modes=[mode])
    return strict_audit_cache.cache_hit(
        cache_entries,
        key=key,
        fingerprint=fingerprint,
    )


def _update_mode_cache(
    *,
    cache_path: Optional[Path],
    cache_entries: Optional[dict],
    root: Path,
    args: object,
    mode: str,
) -> None:
    """Persist one successful strict audit mode cache entry."""
    fingerprint = _cache_fingerprint(root, args=args, modes=[mode])
    strict_audit_cache.update_strict_audit_cache(
        cache_path=cache_path,
        cache_entries=cache_entries,
        key=strict_audit_cache.cache_key([mode]),
        fingerprint=fingerprint,
        extra=_cache_extra(root, args=args, modes=[mode]),
    )


def _run_mode(mode: str, *, args: object, root: Path) -> Optional[Tuple[int, List[str]]]:
    """Run one strict audit mode."""
    if mode == 'mdformat':
        command_line = _build_mdformat_check_command(args=args, root=root)
        code = run_strict_mdformat_check(
            root=root,
            config=str(getattr(args, 'mdformat_config', QUALITY_STRICT_MDFORMAT_CONFIG)),
            files=command_line[_MDFORMAT_COMMAND_FILE_ARG_START:],
        )
        return code, command_line
    command_line = _build_mode_command(mode, args=args, root=root)
    if not command_line:
        return None
    result = run_command(command_line, cwd=root, check=False)
    return command_exit_code(result), command_line


def _build_mode_command(mode: str, *, args: object, root: Path) -> List[str]:
    if mode == 'ruff':
        scope = _existing_scope_paths(root, QUALITY_STRICT_RUFF_SCOPE)
        return [
            'ruff',
            'check',
            '--config',
            str(getattr(args, 'ruff_config', QUALITY_STRICT_RUFF_CONFIG)),
            *scope,
        ]
    if mode == 'markdownlint':
        npx_command = resolve_npx_command(
            str(MARKDOWN_LINT_NPX_PACKAGE),
            install_hint='Install Node.js/npm so markdownlint-cli2 can run.',
            required=False,
        )
        if npx_command is None:
            return []
        scope = _existing_scope_paths(root, QUALITY_STRICT_MARKDOWN_SCOPE)
        return [
            *npx_command,
            '--config',
            str(getattr(args, 'markdownlint_config', QUALITY_STRICT_MARKDOWNLINT_CONFIG)),
            '--no-globs',
            *_markdownlint_scope_args(root, scope),
        ]
    if mode == 'vale':
        scope = _existing_scope_paths(root, QUALITY_STRICT_VALE_SCOPE)
        return [
            'vale',
            '--config',
            str(getattr(args, 'vale_config', QUALITY_STRICT_VALE_CONFIG)),
            *scope,
        ]
    return []


def _run_mode_row(mode: str, *, args: object, root: Path) -> dict:
    """Run one strict audit mode and return a summary row."""
    started = perf_counter()
    mode_result = _run_mode(mode, args=args, root=root)
    elapsed = perf_counter() - started
    if mode_result is None:
        return {
            'mode': mode,
            'exit_code': 2,
            'reason': 'unsupported strict audit mode',
            'elapsed': elapsed,
        }
    code, command_line = mode_result
    return {
        'mode': mode,
        'exit_code': code,
        'command': command_line,
        'elapsed': elapsed,
    }


def _strict_audit_workers(mode_count: int) -> int:
    """Return bounded strict-audit mode parallelism."""
    return max(1, min(int(mode_count or 1), len(QUALITY_STRICT_AUDIT_MODES)))


def _strict_audit_exit_code(rows: Sequence[dict]) -> int:
    """Return the first non-zero strict-audit exit code in display order."""
    for row in rows:
        code = int(row.get('exit_code') or 0)
        if code != 0:
            return code
    return 0


def _build_mdformat_check_command(*, args: object, root: Path) -> List[str]:
    """Return the display argv for the canonical strict mdformat checker."""
    scope = _existing_scope_paths(root, QUALITY_STRICT_MARKDOWN_SCOPE)
    config = str(getattr(args, 'mdformat_config', QUALITY_STRICT_MDFORMAT_CONFIG))
    files = _markdown_file_scope_args(
        root,
        scope,
        exclude_globs=_mdformat_exclude_globs(root, config),
    )
    return ['strict-mdformat', '--config', config, '--check', *files]


def _existing_scope_paths(root: Path, scope: Sequence[str]) -> List[str]:
    """Return configured scope paths that exist in this checkout."""
    existing = []
    for raw_path in scope:
        path = Path(str(raw_path))
        resolved = path if path.is_absolute() else root / path
        if resolved.exists():
            existing.append(str(path))
    return existing


def _markdownlint_scope_args(root: Path, scope: Sequence[str]) -> List[str]:
    """Return markdownlint-cli2 selectors for one strict Markdown scope."""
    selectors = []
    for raw_path in scope:
        path = Path(raw_path)
        resolved = path if path.is_absolute() else root / path
        if resolved.is_dir():
            selectors.append(f'{path.as_posix()}/**/*.md')
        elif resolved.suffix.lower() == '.md':
            selectors.append(':' + path.as_posix())
    return selectors


def _mdformat_config_args(root: Path, config: str) -> List[str]:
    """Return mdformat CLI options from one explicit TOML profile."""
    payload = load_toml_mapping(_resolve_config_path(root, config), encoding='utf-8')
    args: List[str] = []
    wrap = payload.get('wrap')
    if wrap is not None:
        args.extend(['--wrap', str(wrap)])
    end_of_line = payload.get('end_of_line')
    if isinstance(end_of_line, str) and end_of_line:
        args.extend(['--end-of-line', end_of_line])
    if payload.get('number') is True:
        args.append('--number')
    if payload.get('validate') is False:
        args.append('--no-validate')
    for extension in _string_values(payload.get('extensions')):
        args.extend(['--extensions', extension])
    for formatter in _string_values(payload.get('codeformatters')):
        args.extend(['--codeformatters', formatter])
    return args


def _mdformat_exclude_globs(root: Path, config: str) -> List[str]:
    """Return mdformat exclude globs from one explicit TOML profile."""
    payload = load_toml_mapping(_resolve_config_path(root, config), encoding='utf-8')
    return _string_values(payload.get('exclude'))


def _markdown_file_scope_args(
    root: Path,
    scope: Sequence[str],
    *,
    exclude_globs: Sequence[str],
) -> List[str]:
    """Return concrete Markdown file paths selected by one strict audit scope."""
    selected: List[str] = []
    seen = set()
    for raw_path in scope:
        path = Path(raw_path)
        resolved = path if path.is_absolute() else root / path
        for rel_path in _iter_markdown_scope_files(root, resolved):
            if matches_any_path_glob(rel_path, exclude_globs) or rel_path in seen:
                continue
            selected.append(rel_path)
            seen.add(rel_path)
    return selected


def _iter_markdown_scope_files(root: Path, path: Path) -> List[str]:
    """Return repo-relative Markdown files under one path."""
    if path.is_file():
        return [path.relative_to(root).as_posix()] if path.suffix.lower() == '.md' else []
    if not path.is_dir():
        return []
    return [
        candidate.relative_to(root).as_posix()
        for candidate in sorted(path.rglob('*'))
        if candidate.is_file() and candidate.suffix.lower() == '.md'
    ]


def _resolve_config_path(root: Path, config: str) -> Path:
    """Return one absolute config path."""
    path = Path(config)
    return path if path.is_absolute() else root / path


def _string_values(raw: object) -> List[str]:
    """Return string entries from a TOML scalar/list value."""
    if isinstance(raw, str):
        return [raw]
    if not isinstance(raw, list):
        return []
    return [item for item in raw if isinstance(item, str) and item]


def _emit_summary(rows: Sequence[dict]) -> None:
    for row in rows:
        reason = str(row.get('reason') or '').strip()
        suffix = f' ({reason})' if reason else ''
        elapsed = row.get('elapsed')
        elapsed_suffix = ''
        if isinstance(elapsed, (float, int)):
            elapsed_suffix = f' elapsed={float(elapsed):.2f}s'
        emit_line(
            'strict-audit {}: exit_code={}{}{}'.format(
                row.get('mode'),
                row.get('exit_code'),
                suffix,
                elapsed_suffix,
            )
        )


# ============================================================================
# Module State
# ============================================================================

_MDFORMAT_COMMAND_FILE_ARG_START = 4
app, _run_command, _entrypoint_script_path = build_single_command_entrypoint(
    app_help='Run strict quality audits from policy-backed tool configuration.',
    command=command,
    default_script_path=Path(__file__),
)

# ============================================================================
# Main
# ============================================================================


def main(
    argv: Optional[Sequence[str]] = None,
    *,
    entrypoint_path: Optional[Path] = None,
) -> int:
    """CLI entrypoint."""
    return _run_command(argv=argv, entrypoint_path=entrypoint_path)

"""Strict quality audits CLI.

Responsibility: run repository strict-quality lint lanes from policy-backed configuration.
Usage: invoke via ``di-effect repo check quality strict-audits`` or direct module execution.
Boundary: command orchestration only; individual tools own diagnostics and fixes.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from time import perf_counter

import di_effect_tooling.docs.quality.strict.cache as strict_audit_cache
import di_effect_tooling.docs.quality.strict.modes.ruff as strict_ruff
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime.cache import CACHE_PATH_OPTION
from di_effect_tooling.cli.runtime.cache import cache_entry_matches_fingerprint
from di_effect_tooling.cli.runtime.cache import cache_option
from di_effect_tooling.cli.runtime.command import build_single_command_entrypoint
from di_effect_tooling.cli.runtime.command import run_local_prepared_command
from di_effect_tooling.cli.runtime.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime.entrypoint import typer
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
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.repo.policy.checks.quality.markdown_lint import MARKDOWN_LINT_NPX_PACKAGE
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.workflow.execution.primitives.parallel import map_ordered_tasks

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULTS = RuntimeNamespace(
    mode=None,
    refresh_baselines=False,
    continue_on_failure=False,
    ruff_config=str(QUALITY_STRICT_RUFF_CONFIG),
    ruff_output_file=strict_ruff.DEFAULT_RUFF_OUTPUT_FILE,
    ruff_advisory_rules=strict_ruff.DEFAULT_RUFF_ADVISORY_RULES_TEXT,
    ruff_advisory_output_file=strict_ruff.DEFAULT_RUFF_ADVISORY_OUTPUT_FILE,
    ruff_advisory_summary_output_file=strict_ruff.DEFAULT_RUFF_ADVISORY_SUMMARY_OUTPUT_FILE,
    ruff_ignored_advisory_rules=strict_ruff.DEFAULT_RUFF_IGNORED_ADVISORY_RULES_TEXT,
    ruff_ignored_advisory_output_file=strict_ruff.DEFAULT_RUFF_IGNORED_ADVISORY_OUTPUT_FILE,
    ruff_ignored_advisory_summary_output_file=(
        strict_ruff.DEFAULT_RUFF_IGNORED_ADVISORY_SUMMARY_OUTPUT_FILE
    ),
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
PATHS_ARGUMENT = typer.Argument(
    None,
    help='Optional Markdown files or directories for file-scoped strict Vale.',
)

# ============================================================================
# Public API
# ============================================================================


def command(
    ctx: typer.Context,
    paths: list[Path] | None = PATHS_ARGUMENT,
    mode: list[str] | None = MODE_OPTION,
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
    ruff_output_file: str = typer.Option(
        DEFAULTS.ruff_output_file,
        '--ruff-output-file',
        help='JSON report file for strict Ruff diagnostics.',
    ),
    ruff_advisory_rules: str = typer.Option(
        DEFAULTS.ruff_advisory_rules,
        '--ruff-advisory-rules',
        help='Comma-separated Ruff rule selectors for non-blocking advisory diagnostics.',
    ),
    ruff_advisory_output_file: str = typer.Option(
        DEFAULTS.ruff_advisory_output_file,
        '--ruff-advisory-output-file',
        help='JSON report file for non-blocking Ruff advisory diagnostics.',
    ),
    ruff_advisory_summary_output_file: str = typer.Option(
        DEFAULTS.ruff_advisory_summary_output_file,
        '--ruff-advisory-summary-output-file',
        help='JSON summary report file for non-blocking Ruff advisory diagnostics.',
    ),
    ruff_ignored_advisory_rules: str = typer.Option(
        DEFAULTS.ruff_ignored_advisory_rules,
        '--ruff-ignored-advisory-rules',
        help='Comma-separated globally ignored Ruff selectors for non-blocking advisory diagnostics.',
    ),
    ruff_ignored_advisory_output_file: str = typer.Option(
        DEFAULTS.ruff_ignored_advisory_output_file,
        '--ruff-ignored-advisory-output-file',
        help='JSON report file for globally ignored Ruff advisory diagnostics.',
    ),
    ruff_ignored_advisory_summary_output_file: str = typer.Option(
        DEFAULTS.ruff_ignored_advisory_summary_output_file,
        '--ruff-ignored-advisory-summary-output-file',
        help='JSON summary report file for globally ignored Ruff advisory diagnostics.',
    ),
    markdownlint_config: str = typer.Option(
        DEFAULTS.markdownlint_config,
        '--markdownlint-config',
    ),
    mdformat_config: str = typer.Option(DEFAULTS.mdformat_config, '--mdformat-config'),
    vale_config: str = typer.Option(DEFAULTS.vale_config, '--vale-config'),
    cache: bool | None = cache_option(
        'Use cached strict-audit results when inputs are unchanged.',
    ),
    cache_path: str | None = CACHE_PATH_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run strict quality audits."""
    return run_local_prepared_command(
        locals(),
        runner=run_strict_audits,
        script_path=_entrypoint_script_path(),
    )


def run_strict_audits(args: object, *, root: Path | None = None) -> int:
    """Run selected strict audit commands."""
    root_path = Path(root).resolve() if root is not None else repo_root()
    modes = _selected_modes(getattr(args, 'mode', None))
    cache_enabled = strict_audit_cache.resolve_strict_audit_cache_enabled(
        getattr(args, 'cache', None)
    ) and not _has_explicit_paths(args)
    explicit_path_mode_error = _explicit_path_mode_error(args, modes)
    if explicit_path_mode_error:
        emit_line(explicit_path_mode_error)
        return 2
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
    scoped_reuse_rows = []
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
        scoped_reuse_row = _mode_scoped_cache_reuse_row(
            cache_entries,
            root=root_path,
            args=args,
            mode=mode,
            cache_enabled=cache_enabled,
            refresh_baselines=refresh_baselines,
        )
        if scoped_reuse_row is not None:
            scoped_reuse_rows.append(scoped_reuse_row)
            continue
        pending_modes.append(mode)

    executed_rows = map_ordered_tasks(
        pending_modes,
        runner=lambda mode: _run_mode_row(mode, args=args, root=root_path),
        workers=_strict_audit_workers(len(pending_modes)),
    )
    executed_rows = [*scoped_reuse_rows, *executed_rows]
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


def _selected_modes(raw: object) -> list[str]:
    values = raw if isinstance(raw, list) else [raw] if raw else list(QUALITY_STRICT_AUDIT_MODES)
    selected: list[str] = []
    for value in values:
        for token in str(value or '').split(','):
            normalized = token.strip().lower()
            if normalized and normalized not in selected:
                selected.append(normalized)
    return selected


def _cache_fingerprint(root: Path, *, args: object, modes: Sequence[str]) -> str | None:
    return strict_audit_cache.compute_fingerprint(
        root,
        modes=modes,
        ruff_config=str(getattr(args, 'ruff_config', QUALITY_STRICT_RUFF_CONFIG)),
        ruff_output_file=strict_ruff.ruff_output_file_token(args),
        ruff_advisory=_ruff_advisory_cache_inputs(args),
        ruff_ignored_advisory=_ruff_ignored_advisory_cache_inputs(args),
        markdownlint_config=str(
            getattr(args, 'markdownlint_config', QUALITY_STRICT_MARKDOWNLINT_CONFIG)
        ),
        mdformat_config=str(getattr(args, 'mdformat_config', QUALITY_STRICT_MDFORMAT_CONFIG)),
        vale_config=str(getattr(args, 'vale_config', QUALITY_STRICT_VALE_CONFIG)),
    )


def _cache_repo_state(root: Path, *, args: object, modes: Sequence[str]) -> dict | None:
    return strict_audit_cache.compute_repo_state(
        root,
        modes=modes,
        ruff_config=str(getattr(args, 'ruff_config', QUALITY_STRICT_RUFF_CONFIG)),
        ruff_output_file=strict_ruff.ruff_output_file_token(args),
        ruff_advisory=_ruff_advisory_cache_inputs(args),
        ruff_ignored_advisory=_ruff_ignored_advisory_cache_inputs(args),
        markdownlint_config=str(
            getattr(args, 'markdownlint_config', QUALITY_STRICT_MARKDOWNLINT_CONFIG)
        ),
        mdformat_config=str(getattr(args, 'mdformat_config', QUALITY_STRICT_MDFORMAT_CONFIG)),
        vale_config=str(getattr(args, 'vale_config', QUALITY_STRICT_VALE_CONFIG)),
    )


def _cache_extra(root: Path, *, args: object, modes: Sequence[str]) -> dict:
    repo_state = _cache_repo_state(root, args=args, modes=modes)
    return {} if repo_state is None else {'repo_state': repo_state}


def _ruff_advisory_cache_inputs(args: object) -> strict_audit_cache.RuffAdvisoryCacheInputs:
    return strict_audit_cache.RuffAdvisoryCacheInputs(
        rules=strict_ruff.ruff_advisory_rule_tokens(args),
        output_file=strict_ruff.ruff_advisory_output_file_token(args),
        summary_output_file=strict_ruff.ruff_advisory_summary_output_file_token(args),
    )


def _ruff_ignored_advisory_cache_inputs(
    args: object,
) -> strict_audit_cache.RuffAdvisoryCacheInputs:
    mode = strict_ruff.RUFF_IGNORED_ADVISORY_MODE
    return strict_audit_cache.RuffAdvisoryCacheInputs(
        rules=strict_ruff.ruff_advisory_rule_tokens(args, mode=mode),
        output_file=strict_ruff.ruff_advisory_output_file_token(args, mode=mode),
        summary_output_file=strict_ruff.ruff_advisory_summary_output_file_token(
            args,
            mode=mode,
        ),
    )


def _mode_cache_hit(
    cache_entries: dict | None,
    *,
    root: Path,
    args: object,
    mode: str,
) -> bool:
    if not strict_ruff.required_mode_artifacts_exist(root, args=args, mode=mode):
        return False
    key = strict_audit_cache.cache_key([mode])
    repo_state = _cache_repo_state(root, args=args, modes=[mode])
    cached = (cache_entries or {}).get(key)
    if (
        isinstance(cached, dict)
        and repo_state is not None
        and strict_audit_cache.repo_state_scope([mode]).hit(
            root, cached.get('repo_state'), repo_state
        )
    ):
        return True
    fingerprint = _cache_fingerprint(root, args=args, modes=[mode])
    return cache_entry_matches_fingerprint(
        cache_entries or {},
        key=key,
        fingerprint=fingerprint,
    )


def _update_mode_cache(
    *,
    cache_path: Path | None,
    cache_entries: dict | None,
    root: Path,
    args: object,
    mode: str,
) -> None:
    fingerprint = _cache_fingerprint(root, args=args, modes=[mode])
    strict_audit_cache.update_strict_audit_cache(
        cache_path=cache_path,
        cache_entries=cache_entries,
        key=strict_audit_cache.cache_key([mode]),
        fingerprint=fingerprint,
        extra=_cache_extra(root, args=args, modes=[mode]),
    )


def _run_mode(mode: str, *, args: object, root: Path) -> tuple[int, list[str]] | None:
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


def _run_mode_for_files(
    mode: str,
    *,
    args: object,
    root: Path,
    files: Sequence[str],
) -> tuple[int, list[str]] | None:
    if not files:
        return None
    command_line = _build_mode_command_for_files(mode, args=args, root=root, files=files)
    if not command_line:
        return None
    if mode == 'mdformat':
        code = run_strict_mdformat_check(
            root=root,
            config=str(getattr(args, 'mdformat_config', QUALITY_STRICT_MDFORMAT_CONFIG)),
            files=command_line[_MDFORMAT_COMMAND_FILE_ARG_START:],
        )
        return code, command_line
    result = run_command(command_line, cwd=root, check=False)
    return command_exit_code(result), command_line


def _build_mode_command(mode: str, *, args: object, root: Path) -> list[str]:
    if mode == 'ruff':
        scope = _existing_scope_paths(root, QUALITY_STRICT_RUFF_SCOPE)
        return strict_ruff.build_ruff_command(args=args, files=scope)
    if mode == 'ruff-advisory':
        scope = _existing_scope_paths(root, QUALITY_STRICT_RUFF_SCOPE)
        return strict_ruff.build_ruff_advisory_command(args=args, files=scope)
    if mode == strict_ruff.RUFF_IGNORED_ADVISORY_MODE:
        scope = _existing_scope_paths(root, QUALITY_STRICT_RUFF_SCOPE)
        return strict_ruff.build_ruff_advisory_command(args=args, files=scope, mode=mode)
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
        return _build_vale_command(args=args, root=root, files=None)
    return []


def _build_mode_command_for_files(
    mode: str,
    *,
    args: object,
    root: Path,
    files: Sequence[str],
) -> list[str]:
    if mode == 'ruff':
        return strict_ruff.build_ruff_command(args=args, files=files)
    if mode == 'ruff-advisory':
        return strict_ruff.build_ruff_advisory_command(args=args, files=files)
    if mode == strict_ruff.RUFF_IGNORED_ADVISORY_MODE:
        return strict_ruff.build_ruff_advisory_command(args=args, files=files, mode=mode)
    if mode == 'markdownlint':
        npx_command = resolve_npx_command(
            str(MARKDOWN_LINT_NPX_PACKAGE),
            install_hint='Install Node.js/npm so markdownlint-cli2 can run.',
            required=False,
        )
        if npx_command is None:
            return []
        return [
            *npx_command,
            '--config',
            str(getattr(args, 'markdownlint_config', QUALITY_STRICT_MARKDOWNLINT_CONFIG)),
            '--no-globs',
            *_markdownlint_scope_args(root, files),
        ]
    if mode == 'mdformat':
        config = str(getattr(args, 'mdformat_config', QUALITY_STRICT_MDFORMAT_CONFIG))
        return ['strict-mdformat', '--config', config, '--check', *files]
    if mode == 'vale':
        return _build_vale_command(args=args, root=root, files=files)
    return []


def _build_vale_command(
    *,
    args: object,
    root: Path,
    files: Sequence[str] | None,
) -> list[str]:
    scope = list(files or _existing_scope_paths(root, QUALITY_STRICT_VALE_SCOPE))
    return [
        'vale',
        '--config',
        str(getattr(args, 'vale_config', QUALITY_STRICT_VALE_CONFIG)),
        *scope,
    ]


def _mode_scoped_cache_reuse_row(
    cache_entries: dict | None,
    *,
    root: Path,
    args: object,
    mode: str,
    cache_enabled: bool,
    refresh_baselines: bool,
) -> dict | None:
    if not cache_enabled or refresh_baselines or not _mode_supports_scoped_reuse(mode):
        return None
    changed_files = _changed_files_for_mode_cache_reuse(
        cache_entries,
        root=root,
        args=args,
        mode=mode,
    )
    if not changed_files:
        return None
    started = perf_counter()
    mode_result = _run_mode_for_files(mode, args=args, root=root, files=changed_files)
    elapsed = perf_counter() - started
    if mode_result is None:
        return None
    code, command_line = mode_result
    return {
        'mode': mode,
        'exit_code': code,
        'command': command_line,
        'elapsed': elapsed,
        'reason': f'scoped cache reuse: {len(changed_files)} file(s)',
    }


def _changed_files_for_mode_cache_reuse(
    cache_entries: dict | None,
    *,
    root: Path,
    args: object,
    mode: str,
) -> tuple[str, ...] | None:
    cached_repo_state = _cached_mode_repo_state(cache_entries, mode)
    current_repo_state = _cache_repo_state(root, args=args, modes=[mode])
    if cached_repo_state is None or current_repo_state is None:
        return None
    cached_head = cached_repo_state.get('head', '')
    current_head = current_repo_state.get('head', '')
    if not cached_head or not current_head or cached_head == current_head:
        return None
    if cached_repo_state.get('runtime') != current_repo_state.get('runtime'):
        return None
    if cached_repo_state.get('dirty') != current_repo_state.get('dirty') and not (
        _git_worktree_clean(root)
    ):
        return None
    scope, suffixes, exclude_globs = _mode_scoped_reuse_inputs(root, args=args, mode=mode)
    if scope is None:
        return None
    return _changed_scoped_files_between_heads(
        root,
        cached_head=cached_head,
        current_head=current_head,
        mode=mode,
        scope=scope,
        suffixes=suffixes,
        exclude_globs=exclude_globs,
    )


def _cached_mode_repo_state(cache_entries: dict | None, mode: str) -> dict[str, str] | None:
    entry = (cache_entries or {}).get(strict_audit_cache.cache_key([mode]))
    if not isinstance(entry, Mapping):
        return None
    repo_state = entry.get('repo_state')
    if not isinstance(repo_state, Mapping):
        return None
    normalized = {str(key): str(value) for key, value in repo_state.items()}
    return normalized if {'head', 'dirty', 'runtime'} <= set(normalized) else None


def _changed_markdown_files_between_heads(
    root: Path,
    *,
    cached_head: str,
    current_head: str,
    scope: Sequence[str],
) -> tuple[str, ...] | None:
    return _changed_scoped_files_between_heads(
        root,
        cached_head=cached_head,
        current_head=current_head,
        mode='vale',
        scope=scope,
        suffixes=('.md',),
        exclude_globs=(),
    )


def _changed_scoped_files_between_heads(
    root: Path,
    *,
    cached_head: str,
    current_head: str,
    mode: str,
    scope: Sequence[str],
    suffixes: Sequence[str],
    exclude_globs: Sequence[str],
) -> tuple[str, ...] | None:
    pathspecs = _existing_scope_paths(root, scope)
    if not pathspecs:
        return None
    suffix_set = frozenset(suffix.lower() for suffix in suffixes)
    result = run_command(
        [
            'git',
            'diff',
            '--name-only',
            '--diff-filter=ACMRT',
            cached_head,
            current_head,
            '--',
            *pathspecs,
        ],
        cwd=root,
        check=False,
        capture_output=True,
        encoding='utf-8',
    )
    if command_exit_code(result) != 0:
        return None
    selected = []
    seen = set()
    for line in command_stdout(result).splitlines():
        rel_path = line.strip().replace('\\', '/')
        if not rel_path or rel_path in seen:
            continue
        if Path(rel_path).suffix.lower() not in suffix_set:
            continue
        if exclude_globs and matches_any_path_glob(rel_path, exclude_globs):
            continue
        if not matches_any_path_glob(
            rel_path,
            strict_audit_cache.repo_state_scope([mode]).path_globs,
        ):
            continue
        if not (root / rel_path).is_file():
            continue
        selected.append(rel_path)
        seen.add(rel_path)
    return tuple(selected) if selected else None


def _mode_supports_scoped_reuse(mode: str) -> bool:
    return mode in {'ruff', *strict_ruff.RUFF_ADVISORY_MODES, 'markdownlint', 'mdformat', 'vale'}


def _mode_scoped_reuse_inputs(
    root: Path,
    *,
    args: object,
    mode: str,
) -> tuple[Sequence[str] | None, Sequence[str], Sequence[str]]:
    if mode in {'ruff', *strict_ruff.RUFF_ADVISORY_MODES}:
        return QUALITY_STRICT_RUFF_SCOPE, ('.py', '.pyi'), ()
    if mode == 'markdownlint':
        return QUALITY_STRICT_MARKDOWN_SCOPE, ('.md',), ()
    if mode == 'mdformat':
        config = str(getattr(args, 'mdformat_config', QUALITY_STRICT_MDFORMAT_CONFIG))
        return QUALITY_STRICT_MARKDOWN_SCOPE, ('.md',), _mdformat_exclude_globs(root, config)
    if mode == 'vale':
        return QUALITY_STRICT_VALE_SCOPE, ('.md',), ()
    return None, (), ()


def _git_worktree_clean(root: Path) -> bool:
    result = run_command(
        ['git', 'status', '--porcelain', '--untracked-files=all'],
        cwd=root,
        check=False,
        capture_output=True,
        encoding='utf-8',
    )
    return command_exit_code(result) == 0 and command_stdout(result).strip() == ''


def _run_mode_row(mode: str, *, args: object, root: Path) -> dict:
    started = perf_counter()
    explicit_vale_files = _explicit_vale_files(root, args=args)
    if explicit_vale_files is not None:
        if not explicit_vale_files:
            return {
                'mode': mode,
                'exit_code': 0,
                'reason': 'no scoped files',
                'elapsed': perf_counter() - started,
            }
        mode_result = _run_mode_for_files(mode, args=args, root=root, files=explicit_vale_files)
    else:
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
    row_code, reason = strict_ruff.mode_row_exit(mode, code, root=root, args=args)
    return {
        'mode': mode,
        'exit_code': row_code,
        'command': command_line,
        'elapsed': elapsed,
        **({'reason': reason} if reason else {}),
    }


def _strict_audit_workers(mode_count: int) -> int:
    return max(1, min(int(mode_count or 1), len(QUALITY_STRICT_AUDIT_MODES)))


def _has_explicit_paths(args: object) -> bool:
    return bool(getattr(args, 'paths', None))


def _explicit_path_mode_error(args: object, modes: Sequence[str]) -> str:
    if not _has_explicit_paths(args):
        return ''
    unsupported = [mode for mode in modes if mode != 'vale']
    if not unsupported:
        return ''
    return 'strict-audit file scope supports --mode vale only'


def _explicit_vale_files(root: Path, *, args: object) -> tuple[str, ...] | None:
    raw_paths = getattr(args, 'paths', None)
    if not raw_paths:
        return None
    selected: list[str] = []
    seen = set()
    for raw_path in raw_paths:
        for rel_path in _iter_explicit_markdown_paths(root, Path(raw_path)):
            if rel_path in seen:
                continue
            if not matches_any_path_glob(
                rel_path,
                strict_audit_cache.repo_state_scope(['vale']).path_globs,
            ):
                continue
            selected.append(rel_path)
            seen.add(rel_path)
    return tuple(selected)


def _iter_explicit_markdown_paths(root: Path, path: Path) -> list[str]:
    resolved = path if path.is_absolute() else root / path
    if not resolved.exists():
        return []
    if resolved.is_dir():
        return _iter_markdown_scope_files(root, resolved)
    if resolved.suffix.lower() != '.md':
        return []
    try:
        return [resolved.resolve().relative_to(root).as_posix()]
    except ValueError:
        return []


def _strict_audit_exit_code(rows: Sequence[dict]) -> int:
    for row in rows:
        code = int(row.get('exit_code') or 0)
        if code != 0:
            return code
    return 0


def _build_mdformat_check_command(*, args: object, root: Path) -> list[str]:
    scope = _existing_scope_paths(root, QUALITY_STRICT_MARKDOWN_SCOPE)
    config = str(getattr(args, 'mdformat_config', QUALITY_STRICT_MDFORMAT_CONFIG))
    files = _markdown_file_scope_args(
        root,
        scope,
        exclude_globs=_mdformat_exclude_globs(root, config),
    )
    return ['strict-mdformat', '--config', config, '--check', *files]


def _existing_scope_paths(root: Path, scope: Sequence[str]) -> list[str]:
    existing = []
    for raw_path in scope:
        path = Path(str(raw_path))
        resolved = path if path.is_absolute() else root / path
        if resolved.exists():
            existing.append(str(path))
    return existing


def _markdownlint_scope_args(root: Path, scope: Sequence[str]) -> list[str]:
    selectors = []
    for raw_path in scope:
        path = Path(raw_path)
        resolved = path if path.is_absolute() else root / path
        if resolved.is_dir():
            selectors.append(f'{path.as_posix()}/**/*.md')
        elif resolved.suffix.lower() == '.md':
            selectors.append(':' + path.as_posix())
    return selectors


def _mdformat_exclude_globs(root: Path, config: str) -> list[str]:
    payload = load_toml_mapping(_resolve_config_path(root, config), encoding='utf-8')
    return _string_values(payload.get('exclude'))


def _markdown_file_scope_args(
    root: Path,
    scope: Sequence[str],
    *,
    exclude_globs: Sequence[str],
) -> list[str]:
    selected: list[str] = []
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


def _iter_markdown_scope_files(root: Path, path: Path) -> list[str]:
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
    path = Path(config)
    return path if path.is_absolute() else root / path


def _string_values(raw: object) -> list[str]:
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
    argv: Sequence[str] | None = None,
    *,
    entrypoint_path: Path | None = None,
) -> int:
    """CLI entrypoint."""
    return _run_command(argv=argv, entrypoint_path=entrypoint_path)

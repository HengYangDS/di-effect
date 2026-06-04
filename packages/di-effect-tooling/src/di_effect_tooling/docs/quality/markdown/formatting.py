"""Canonical markdown formatting CLI."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.docs.quality.markdown.cache as markdown_check_cache
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_check
from di_effect_tooling.cli.runtime_support.cache import CACHE_PATH_OPTION
from di_effect_tooling.cli.runtime_support.cache import cache_option
from di_effect_tooling.cli.runtime_support.command import run_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option
from di_effect_tooling.cli.runtime_support.contracts.targets import TARGETS_FILE_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.docs.quality.scan_runtime import default_markdown_roots
from di_effect_tooling.docs.quality.scan_runtime import selected_markdown_paths
from di_effect_tooling.docs.quality.strict.modes.mdformat import apply_strict_mdformat
from di_effect_tooling.docs.quality.strict.modes.mdformat import run_strict_mdformat_check
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_MDFORMAT_CONFIG
from di_effect_tooling.repo.python.target_files import apply_scoped_target_paths
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run canonical markdown formatting checks.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(None, help='Markdown files or directories to check.')


@app.command()
def run(
    ctx: typer.Context,
    paths: list[Path] = PATHS_ARGUMENT,
    check: bool = check_option(help_text=None),
    include_ssot: bool = typer.Option(False, '--include-ssot'),
    cache: bool | None = cache_option(
        'Use cache to skip markdown format checks when inputs are unchanged.',
    ),
    cache_path: str | None = CACHE_PATH_OPTION,
    targets_file: Path | None = TARGETS_FILE_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command workflow."""
    return run_prepared_command(
        locals(),
        overrides={'path_glob_matcher': matches_any_path_glob},
        post_prepare=apply_scoped_target_paths,
        runner=_run_markdown_conventions_scan,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run_markdown_conventions_scan(args: object) -> int:
    root = repo_root()
    raw_paths = getattr(args, 'paths', None)
    matcher = getattr(args, 'path_glob_matcher', matches_any_path_glob)
    if not callable(matcher):
        matcher = matches_any_path_glob
    paths = selected_markdown_paths(
        raw_paths,
        default_roots=default_markdown_roots(
            include_ssot=bool(getattr(args, 'include_ssot', False))
        ),
        root=root,
        path_glob_matcher=matcher,
    )
    if not paths:
        emit_check_skip('Markdown conventions', reason='no markdown files selected')
        return 0
    selected_files = tuple(path.as_posix() for path in paths)
    config = str(QUALITY_STRICT_MDFORMAT_CONFIG)
    if not bool(getattr(args, 'check', False)):
        return apply_strict_mdformat(root=root, config=config, files=selected_files)

    cache_key = markdown_check_cache.cache_key_for_simple_scan('Markdown conventions', args)
    cache_spec = (
        markdown_check_cache.cache_spec_for_key(cache_key) if cache_key is not None else None
    )
    if cache_spec is None:
        return run_strict_mdformat_check(root=root, config=config, files=selected_files)
    return run_fingerprint_check(
        title='Markdown conventions',
        root=root,
        cache_env=cache_spec.cache_env,
        cache_path_env=cache_spec.cache_path_env,
        default_path=cache_spec.default_path,
        cache_version=cache_spec.version,
        cache_key=cache_spec.key,
        fingerprint_provider=lambda: markdown_check_cache.compute_markdown_check_fingerprint(
            root,
            key=cache_spec.key,
            selected_paths=paths,
            raw_paths=raw_paths or (),
            option_tokens=markdown_check_cache.option_tokens_for_args(args),
            extra_input_paths=(root / config,),
        ),
        run_check=lambda _cache_state: run_strict_mdformat_check(
            root=root,
            config=config,
            files=selected_files,
        ),
        value=getattr(args, 'cache', None),
        path_value=getattr(args, 'cache_path', None),
    )


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)

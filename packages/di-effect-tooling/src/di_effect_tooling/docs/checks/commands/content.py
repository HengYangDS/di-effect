"""Package-owned content-surface documentation checks.

Responsibility: expose the canonical CLI family for Markdown/content/tooling checks.
Usage: invoke via ``di-effect docs check content <command>``.
Boundary: CLI option binding plus small local helpers; core validation stays in sibling packages.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.docs.content.lychee_links as lychee_links
import di_effect_tooling.docs.content.markdown.line_breaks.validation as markdown_line_break_validation
import di_effect_tooling.docs.content.markdown.reference_labels.validation as markdown_reference_labels
import di_effect_tooling.docs.content.runtime as content_runtime
from di_effect_core.typing.dynamic import DynamicValue
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.runtime.cache import CACHE_PATH_OPTION
from di_effect_tooling.cli.runtime.cache import cache_option
from di_effect_tooling.cli.runtime.command import run_prepared_command
from di_effect_tooling.cli.runtime.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime.config import param_uses_default
from di_effect_tooling.cli.runtime.config import prepare_cli_args
from di_effect_tooling.cli.runtime.contracts.options import false_option
from di_effect_tooling.cli.runtime.contracts.targets import TARGETS_FILE_OPTION
from di_effect_tooling.cli.runtime.entrypoint import typer
from di_effect_tooling.cli.runtime.entrypoint import typer_app_main
from di_effect_tooling.docs.checks._catalog import _LYCHEE_CONFIG
from di_effect_tooling.repo.policy.checks.surfaces.boundaries.docs_toml_helper_usage import (
    DOCS_TOML_HELPER_CHECK_TITLE,
)
from di_effect_tooling.repo.policy.checks.surfaces.boundaries.docs_toml_helper_usage import (
    DOCS_TOML_HELPER_HINT,
)
from di_effect_tooling.repo.policy.checks.surfaces.boundaries.docs_toml_helper_usage import (
    collect_docs_toml_helper_usage_issues,
)
from di_effect_tooling.repo.python.target_files import apply_scoped_target_paths
from di_effect_tooling.repo.python.target_files import apply_scoped_target_strings
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================


def _validation_surface(title: str) -> RuntimeNamespace:
    def _run_content_scan(args: object) -> int:
        return content_runtime.run_content_scan(args, title=title)

    return RuntimeNamespace(
        DEFAULT_ROOT=content_runtime.DEFAULT_ROOT,
        DEFAULT_INCLUDE_ARCHIVE=content_runtime.DEFAULT_INCLUDE_ARCHIVE,
        DEFAULT_INCLUDE_TRANSLATION_BACKUP=content_runtime.DEFAULT_INCLUDE_TRANSLATION_BACKUP,
        DEFAULT_EXCLUDE_DIRS=content_runtime.DEFAULT_EXCLUDE_DIRS,
        DEFAULT_ONLY_READMES=content_runtime.DEFAULT_ONLY_READMES,
        DEFAULT_REDIRECTS=content_runtime.DEFAULT_REDIRECTS,
        DEFAULT_BASELINE=content_runtime.DEFAULT_BASELINE,
        DEFAULT_REGISTRY=Path(content_runtime.DEFAULT_REGISTRY),
        run=_run_content_scan,
    )


doc_anchor_validation = _validation_surface('Documentation anchor validation')
doc_format_validation = _validation_surface('Documentation format validation')
heading_numbering_validation = _validation_surface('Documentation heading-numbering validation')
markdown_math_formula_validation = _validation_surface('Markdown math-formula validation')
native_markdown_validation = _validation_surface('Native Markdown validation')
markdown_structure_validation = _validation_surface('Markdown structure validation')
label_length_validation = _validation_surface('Mermaid label-length validation')
doc_module_command_validation = _validation_surface('Documentation command validation')
doc_import_validation = _validation_surface('Documentation import validation')
sidecar_validation = _validation_surface('Documentation sidecar validation')
_DOC_ANCHOR_DEFAULTS = RuntimeNamespace(
    root=doc_anchor_validation.DEFAULT_ROOT,
    include_archive=doc_anchor_validation.DEFAULT_INCLUDE_ARCHIVE,
    include_translation_backup=doc_anchor_validation.DEFAULT_INCLUDE_TRANSLATION_BACKUP,
    exclude_dirs=doc_anchor_validation.DEFAULT_EXCLUDE_DIRS,
    only_readmes=doc_anchor_validation.DEFAULT_ONLY_READMES,
    redirects=doc_anchor_validation.DEFAULT_REDIRECTS,
)
DOCS_TOML_HELPER_CHECK = RootIssueCheck(
    DOCS_TOML_HELPER_CHECK_TITLE,
    collect_issues=collect_docs_toml_helper_usage_issues,
    hint=DOCS_TOML_HELPER_HINT,
    resolve_root=repo_root,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run package-owned documentation content checks.', add_completion=False)

_COMMON_PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to scan.',
)

_FORMAT_PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to check (defaults to docs).',
)

_IMPORT_PATHS_ARGUMENT = typer.Argument(
    None,
    help='Markdown files or command-surface roots to scan.',
)

_LABEL_LENGTH_PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to scan (defaults to root/*.md).',
)

_DOC_FORMAT_BASELINE_OPTION = typer.Option(
    None
    if doc_format_validation.DEFAULT_BASELINE is None
    else str(doc_format_validation.DEFAULT_BASELINE),
    '--baseline',
    help='Baseline file with known issues to ignore.',
)

_DOC_FORMAT_UPDATE_BASELINE_OPTION = false_option(
    '--update-baseline',
    help='Write current issues to the baseline file and exit.',
)

_DOC_FORMAT_NO_BASELINE_OPTION = false_option(
    '--no-baseline',
    help='Ignore baseline file even if it exists.',
)

_DOC_FORMAT_WARN_ONLY_OPTION = false_option(
    '--warn-only',
    help='Exit with 0 even if issues are found.',
)

_DOC_FORMAT_JOBS_OPTION = typer.Option(
    0,
    '--jobs',
    '-j',
    help='Number of parallel workers (0 = auto).',
)

_HEADING_NUMBERING_ROOT_OPTION = typer.Option(
    '.',
    '--root',
    help='Repository root directory.',
)

_SIDECAR_REGISTRY_OPTION = typer.Option(
    sidecar_validation.DEFAULT_REGISTRY.as_posix(),
    '--registry',
    help='Path to registry.toml.',
)

_LYCHEE_PROBE_OPTION = typer.Option(
    'external-links',
    '--probe',
    help='Lychee probe to run: external-links or local-anchors.',
)

_LYCHEE_CONFIG_OPTION = typer.Option(
    Path(_LYCHEE_CONFIG),
    '--lychee-config',
    help='Lychee configuration file.',
)


@app.command(name='doc-format')
def _doc_format(  # noqa: PLR0913
    ctx: typer.Context,
    baseline: str | None = _DOC_FORMAT_BASELINE_OPTION,
    *,
    update_baseline: bool = _DOC_FORMAT_UPDATE_BASELINE_OPTION,
    no_baseline: bool = _DOC_FORMAT_NO_BASELINE_OPTION,
    warn_only: bool = _DOC_FORMAT_WARN_ONLY_OPTION,
    jobs: int = _DOC_FORMAT_JOBS_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    targets_file: Path | None = TARGETS_FILE_OPTION,
    paths: list[Path] = _FORMAT_PATHS_ARGUMENT,
) -> int:
    baseline_is_default = param_uses_default(ctx, 'baseline')
    return run_prepared_command(
        locals(),
        post_prepare=_prepare_doc_format_args,
        runner=doc_format_validation.run,
    )


@app.command(name='markdown-line-breaks')
def _markdown_line_breaks(
    ctx: typer.Context,
    paths: list[Path] = _COMMON_PATHS_ARGUMENT,
    *,
    cache: bool | None = cache_option(
        'Use cache to skip markdown line-break checks when inputs are unchanged.',
    ),
    cache_path: str | None = CACHE_PATH_OPTION,
    targets_file: Path | None = TARGETS_FILE_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_paths,
        runner=markdown_line_break_validation.run,
    )


@app.command(name='markdown-math-formulas')
def _markdown_math_formulas(
    ctx: typer.Context,
    paths: list[Path] = _COMMON_PATHS_ARGUMENT,
    *,
    cache: bool | None = cache_option(
        'Use cache to skip markdown math checks when inputs are unchanged.',
    ),
    cache_path: str | None = CACHE_PATH_OPTION,
    targets_file: Path | None = TARGETS_FILE_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_paths,
        runner=markdown_math_formula_validation.run,
    )


@app.command(name='reference-labels')
def _reference_labels(
    ctx: typer.Context,
    paths: list[Path] = _COMMON_PATHS_ARGUMENT,
    *,
    include_archive: bool = typer.Option(
        markdown_reference_labels.DEFAULT_INCLUDE_ARCHIVE,
        '--include-archive',
        help='Include archived Markdown records in semantic reference-label validation.',
    ),
    cache: bool | None = cache_option(
        'Use cache to skip markdown reference-label checks when inputs are unchanged.',
    ),
    cache_path: str | None = CACHE_PATH_OPTION,
    targets_file: Path | None = TARGETS_FILE_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_paths,
        runner=markdown_reference_labels.run,
    )


@app.command(name='native-markdown')
def _native_markdown(
    ctx: typer.Context,
    paths: list[Path] = _COMMON_PATHS_ARGUMENT,
    targets_file: Path | None = TARGETS_FILE_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_paths,
        runner=native_markdown_validation.run,
    )


@app.command(name='doc-anchors')
def _doc_anchors(  # noqa: PLR0913
    ctx: typer.Context,
    root: str = typer.Option(_DOC_ANCHOR_DEFAULTS.root, '--root', help='Docs root to scan.'),
    *,
    include_archive: bool = typer.Option(
        _DOC_ANCHOR_DEFAULTS.include_archive,
        '--include-archive',
        help='Include docs archives in scan.',
    ),
    include_translation_backup: bool = typer.Option(
        _DOC_ANCHOR_DEFAULTS.include_translation_backup,
        '--include-translation-backup',
        help='Include translation backup folders.',
    ),
    exclude_dirs: str = typer.Option(
        _DOC_ANCHOR_DEFAULTS.exclude_dirs,
        '--exclude-dirs',
        help='Comma-separated directory names to exclude.',
    ),
    only_readmes: bool = typer.Option(
        _DOC_ANCHOR_DEFAULTS.only_readmes,
        '--only-readmes',
        help='Scan only README.md files under root.',
    ),
    redirects: str = typer.Option(
        _DOC_ANCHOR_DEFAULTS.redirects,
        '--redirects',
        help='Redirect map TOML path for migrated docs.',
    ),
    paths: list[Path] = _COMMON_PATHS_ARGUMENT,
    targets_file: Path | None = TARGETS_FILE_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_paths,
        runner=doc_anchor_validation.run,
    )


@app.command(name='heading-numbering')
def _heading_numbering(
    ctx: typer.Context,
    root: str = _HEADING_NUMBERING_ROOT_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(locals(), runner=heading_numbering_validation.run)


@app.command(name='doc-sidecars')
def _doc_sidecars(
    ctx: typer.Context,
    registry: str = _SIDECAR_REGISTRY_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(locals(), runner=sidecar_validation.run)


@app.command(name='markdown-structure')
def _markdown_structure(
    ctx: typer.Context,
    paths: list[Path] = _COMMON_PATHS_ARGUMENT,
    *,
    cache: bool | None = cache_option(
        'Use cache to skip markdown structure checks when inputs are unchanged.',
    ),
    cache_path: str | None = CACHE_PATH_OPTION,
    targets_file: Path | None = TARGETS_FILE_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_paths,
        runner=markdown_structure_validation.run,
    )


@app.command(name='mermaid-label-length')
def _mermaid_label_length(
    ctx: typer.Context,
    root: str = typer.Option('.', '--root', help='Root directory to scan.'),
    max_len: int = typer.Option(18, '--max-len', help='Max label length.'),
    paths: list[Path] = _LABEL_LENGTH_PATHS_ARGUMENT,
    targets_file: Path | None = TARGETS_FILE_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(
        locals(),
        prepare_args=prepare_cli_args,
        post_prepare=apply_scoped_target_paths,
        runner=label_length_validation.run,
    )


@app.command(name='doc-imports')
def _doc_imports(
    ctx: typer.Context,
    paths: list[str] | None = _IMPORT_PATHS_ARGUMENT,
    targets_file: Path | None = TARGETS_FILE_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_strings,
        runner=doc_import_validation.run,
    )


@app.command(name='doc-modules')
def _doc_modules(
    ctx: typer.Context,
    paths: list[str] | None = _IMPORT_PATHS_ARGUMENT,
    targets_file: Path | None = TARGETS_FILE_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_strings,
        runner=doc_module_command_validation.run,
    )


@app.command(name='toml-helper-usage')
def _toml_helper_usage() -> int:
    return DOCS_TOML_HELPER_CHECK.run(argv=())


@app.command(name='link-probe')
def _link_probe(
    ctx: typer.Context,
    probe: str = _LYCHEE_PROBE_OPTION,
    lychee_config: Path = _LYCHEE_CONFIG_OPTION,
    paths: list[Path] = _COMMON_PATHS_ARGUMENT,
    targets_file: Path | None = TARGETS_FILE_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_paths,
        runner=lychee_links.run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _mark_non_default_baseline(args: DynamicValue) -> None:
    if 'baseline' in getattr(args, 'applied_sources', {}):
        args.baseline_is_default = False


def _prepare_doc_format_args(args: DynamicValue) -> object:
    _mark_non_default_baseline(args)
    return apply_scoped_target_paths(args)


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)

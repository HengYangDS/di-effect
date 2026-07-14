"""Package-owned quality-surface documentation checks.

Responsibility: expose the canonical CLI family for documentation quality checks.
Usage: invoke via ``di-effect docs check quality <command>``.
Boundary: CLI option binding plus small family-local helpers; underlying analysis lives elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.docs.quality.corpus.depth as corpus_depth
import di_effect_tooling.docs.quality.corpus.no_cjk as corpus_no_cjk
import di_effect_tooling.docs.quality.corpus.size as corpus_size
import di_effect_tooling.docs.quality.corpus.uniqueness as corpus_uniqueness
import di_effect_tooling.docs.quality.decisions.adr_code_links as adr_code_links_runtime
import di_effect_tooling.docs.quality.decisions.adr_metadata as adr_metadata_runtime
import di_effect_tooling.docs.quality.decisions.dec_code_links as dec_code_links_runtime
import di_effect_tooling.docs.quality.decisions.dec_metadata as dec_metadata_runtime
import di_effect_tooling.docs.quality.decisions.decision_automation.artifacts as decision_artifacts_runtime
import di_effect_tooling.docs.quality.decisions.decision_integrity as decision_integrity_runtime
import di_effect_tooling.docs.quality.decisions.decision_version_guard.runtime as decision_version_guard_runtime
import di_effect_tooling.docs.quality.decisions.record_family.boundary as decision_boundary_runtime
import di_effect_tooling.docs.quality.decisions.record_family.symmetry as decision_family_symmetry_runtime
import di_effect_tooling.docs.quality.decisions.structural.conflicts as decision_conflicts_runtime
import di_effect_tooling.docs.quality.markdown.lint_check as markdown_lint_check
import di_effect_tooling.docs.quality.scan_runtime as scan_runtime
import di_effect_tooling.docs.quality.signals.freshness as docs_freshness
import di_effect_tooling.docs.quality.signals.metrics as doc_metrics_runtime
import di_effect_tooling.docs.quality.sphinx_mermaid_artifacts as sphinx_mermaid_artifacts_runtime
import di_effect_tooling.docs.quality.version_history as version_history_runtime
from di_effect_tooling.cli.runtime.cache import CACHE_PATH_OPTION
from di_effect_tooling.cli.runtime.cache import cache_option
from di_effect_tooling.cli.runtime.command import run_prepared_command
from di_effect_tooling.cli.runtime.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime.contracts.changed_scope import base_ref_option
from di_effect_tooling.cli.runtime.contracts.changed_scope import changed_only_option
from di_effect_tooling.cli.runtime.contracts.changed_scope import head_ref_option
from di_effect_tooling.cli.runtime.contracts.options import false_option
from di_effect_tooling.cli.runtime.contracts.options import true_option
from di_effect_tooling.cli.runtime.contracts.surface import json_option
from di_effect_tooling.cli.runtime.contracts.targets import TARGETS_FILE_OPTION
from di_effect_tooling.cli.runtime.entrypoint import typer
from di_effect_tooling.cli.runtime.entrypoint import typer_app_main
from di_effect_tooling.lint.paths.markdown import MERMAID_CONFIG
from di_effect_tooling.repo.artifact_defaults import DOCS_ARTIFACTS
from di_effect_tooling.repo.python.target_files import apply_scoped_target_paths
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Types and Constants
# ============================================================================


def _run_mermaid_render_scan(args: object) -> int:
    return scan_runtime.run_simple_scan(args, title='Mermaid render')


mermaid_rendering = RuntimeNamespace(
    DEFAULT_ROOT=Path('docs'),
    DEFAULT_CONFIG=MERMAID_CONFIG,
    DEFAULT_OUTPUT=Path(DOCS_ARTIFACTS.mermaid_dir),
    run=_run_mermaid_render_scan,
)
_MERMAID_RENDER_DEFAULTS = RuntimeNamespace(
    root=str(mermaid_rendering.DEFAULT_ROOT),
    mermaid_config=str(mermaid_rendering.DEFAULT_CONFIG),
    output_dir=str(mermaid_rendering.DEFAULT_OUTPUT),
    jobs=0,
    cache=True,
    forbid_inline_neutral_theme=False,
    strip_default_renderer=False,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run package-owned documentation quality checks.', add_completion=False)

_COMMON_PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to scan.',
)

_ADR_PATHS_ARGUMENT = typer.Argument(
    None,
    help='ADR files or directories to scan.',
)

_DEC_PATHS_ARGUMENT = typer.Argument(
    None,
    help='DEC files or directories to scan.',
)

_FRESHNESS_PATHS_ARGUMENT = typer.Argument(
    None,
    help='Docs to check (defaults to signal-driven selection).',
)

_METRICS_PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to include in the metrics report.',
)

_LINT_CONFIG_OPTION = typer.Option(
    str(markdown_lint_check.DEFAULT_CONFIG),
    '--lint-config',
    help='Config file path for markdownlint-cli2.',
)

_SSOT_PATHS_ARGUMENT = typer.Argument(
    None,
    help='Markdown files or directories to scan.',
)

_BASE_OPTION = base_ref_option(
    'Git base ref for changed-scope resolution when no paths are provided.'
)

_HEAD_OPTION = head_ref_option(
    'Git head ref for changed-scope resolution when no paths are provided.'
)

_ALL_OPTION = false_option(
    '--all',
    help='Scan the full governed SSOT documentation surface.',
)

_WARN_ONLY_OPTION = false_option(
    '--warn-only',
    help='Report findings without failing.',
)

_UPDATE_DERIVED_OPTION = false_option(
    '--update-derived',
    help='Rewrite derived implementation-to-decision rows from the forward mapping.',
)

_UPDATE_DECISION_ARTIFACTS_OPTION = false_option(
    '--update-derived',
    help='Rewrite generated ADR/DEC README indexes and dependency maps from primary records.',
)


@app.command(name='doc-depth')
def _doc_depth(
    ctx: typer.Context,
    root: str = typer.Option(corpus_depth.DEFAULT_ROOT, '--root', help='Root directory to scan.'),
    max_depth: int = typer.Option(
        corpus_depth.DEFAULT_MAX_DEPTH,
        '--max-depth',
        help='Maximum allowed nesting depth.',
    ),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(locals(), runner=corpus_depth.run)


@app.command(name='doc-freshness')
def _doc_freshness(  # noqa: PLR0913
    ctx: typer.Context,
    governance_config: str = typer.Option(
        str(docs_freshness.DEFAULT_GOVERNANCE),
        '--governance-config',
        help='Governance config path.',
    ),
    *,
    changed_only: bool = changed_only_option(
        'Check changed/signal-driven docs only or all governed docs.',
        default=docs_freshness.DEFAULT_CHANGED_ONLY,
        flags='--changed-only/--all',
    ),
    base: str | None = base_ref_option('Git base ref for changed-only diff.'),
    head: str | None = head_ref_option('Git head ref for changed-only diff.'),
    propose_archive: bool = false_option(
        '--propose-archive',
        help='Write stale docs to var/reports/docs/archive-candidates.json.',
    ),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    targets_file: Path | None = TARGETS_FILE_OPTION,
    paths: list[Path] = _FRESHNESS_PATHS_ARGUMENT,
) -> int:
    return run_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_paths,
        runner=docs_freshness.run,
    )


@app.command(name='version-history')
def _version_history(
    ctx: typer.Context,
    paths: list[Path] = _FRESHNESS_PATHS_ARGUMENT,
    targets_file: Path | None = TARGETS_FILE_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_paths,
        runner=version_history_validation.run,
    )


@app.command(name='adr-metadata')
def _adr_metadata(
    ctx: typer.Context,
    paths: list[Path] = _ADR_PATHS_ARGUMENT,
    targets_file: Path | None = TARGETS_FILE_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_paths,
        runner=adr_metadata_validation.run,
    )


@app.command(name='adr-code-links')
def _adr_code_links(
    ctx: typer.Context,
    *,
    update_derived: bool = _UPDATE_DERIVED_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(locals(), runner=adr_code_links_validation.run)


@app.command(name='dec-metadata')
def _dec_metadata(
    ctx: typer.Context,
    paths: list[Path] = _DEC_PATHS_ARGUMENT,
    targets_file: Path | None = TARGETS_FILE_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_paths,
        runner=dec_metadata_validation.run,
    )


@app.command(name='dec-code-links')
def _dec_code_links(
    ctx: typer.Context,
    *,
    update_derived: bool = _UPDATE_DERIVED_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(locals(), runner=dec_code_links_validation.run)


@app.command(name='decision-integrity')
def _decision_integrity(
    ctx: typer.Context,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(locals(), runner=decision_integrity_validation.run)


@app.command(name='decision-conflicts')
def _decision_conflicts(
    ctx: typer.Context,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(locals(), runner=decision_conflicts_validation.run)


@app.command(name='decision-artifacts')
def _decision_artifacts(
    ctx: typer.Context,
    *,
    update_derived: bool = _UPDATE_DECISION_ARTIFACTS_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(locals(), runner=decision_artifacts_validation.run)


@app.command(name='decision-family-symmetry')
def _decision_family_symmetry(
    ctx: typer.Context,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(locals(), runner=decision_family_symmetry_validation.run)


@app.command(name='decision-version-guard')
def _decision_version_guard(
    ctx: typer.Context,
    base_ref: str = typer.Option(
        'AUTO',
        '--base-ref',
        help='Git ref used as the semantic diff base; AUTO checks worktree diffs or the latest commit.',
    ),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(locals(), runner=decision_version_guard_validation.run)


@app.command(name='decision-boundary')
def _decision_boundary(
    ctx: typer.Context,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(locals(), runner=decision_boundary_validation.run)


@app.command(name='superseded-adr-refs')
def _superseded_adr_refs(
    ctx: typer.Context,
    root: str = typer.Option('docs', '--root', help='Root directory to scan.'),
    index: str = typer.Option('docs/decisions/adr/adr-index.md', '--index', help='ADR index path.'),
    paths: list[Path] = _SSOT_PATHS_ARGUMENT,
    targets_file: Path | None = TARGETS_FILE_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_paths,
        runner=superseded_adr_refs_validation.run,
    )


@app.command(name='ssot-metadata')
def _ssot_metadata(
    ctx: typer.Context,
    paths: list[Path] = _SSOT_PATHS_ARGUMENT,
    base: str | None = _BASE_OPTION,
    head: str | None = _HEAD_OPTION,
    *,
    scan_all: bool = _ALL_OPTION,
    warn_only: bool = _WARN_ONLY_OPTION,
    targets_file: Path | None = TARGETS_FILE_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_paths,
        runner=ssot_metadata_validation.run,
    )


@app.command(name='markdown-format')
def _markdown_format(
    ctx: typer.Context,
    paths: list[Path] = _COMMON_PATHS_ARGUMENT,
    *,
    cache: bool | None = cache_option(
        'Use cache to skip markdown format checks when inputs are unchanged.',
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
        runner=markdown_conventions_validation.run,
    )


@app.command(name='markdown-format-idempotence')
def _markdown_format_idempotence(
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
        runner=markdown_format_idempotence_runtime.run,
    )


@app.command(name='markdown-lint')
def _markdown_lint(
    ctx: typer.Context,
    config: str = _LINT_CONFIG_OPTION,
    *,
    cache: bool | None = cache_option(
        'Use cache to skip markdownlint when inputs are unchanged.',
    ),
    cache_path: str | None = CACHE_PATH_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    targets_file: Path | None = TARGETS_FILE_OPTION,
    paths: list[Path] = _COMMON_PATHS_ARGUMENT,
) -> int:
    return run_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_paths,
        runner=markdown_lint_check.run,
    )


@app.command(name='mermaid-render')
def _mermaid_render(  # noqa: PLR0913
    ctx: typer.Context,
    root: str = typer.Option(
        _MERMAID_RENDER_DEFAULTS.root,
        '--root',
        help='Root directory to scan for Markdown files.',
    ),
    mermaid_config: str = typer.Option(
        _MERMAID_RENDER_DEFAULTS.mermaid_config,
        '--mermaid-config',
        help='Mermaid CLI config file path.',
    ),
    output_dir: str = typer.Option(
        _MERMAID_RENDER_DEFAULTS.output_dir,
        '--output-dir',
        help='Output directory for rendered Mermaid diagrams.',
    ),
    jobs: int = typer.Option(
        _MERMAID_RENDER_DEFAULTS.jobs,
        '--jobs',
        '-j',
        help='Number of parallel render jobs (0 = auto).',
    ),
    *,
    cache: bool = cache_option(
        'Reuse renders when Mermaid blocks are unchanged.',
        default=bool(_MERMAID_RENDER_DEFAULTS.cache),
    ),
    forbid_inline_neutral_theme: bool = typer.Option(
        _MERMAID_RENDER_DEFAULTS.forbid_inline_neutral_theme,
        '--forbid-inline-neutral-theme/--allow-inline-neutral-theme',
        help='Fail when Mermaid blocks use retired inline theme "neutral".',
    ),
    strip_default_renderer: bool = typer.Option(
        _MERMAID_RENDER_DEFAULTS.strip_default_renderer,
        '--strip-default-renderer/--keep-default-renderer',
        help='Strip inline flowchart.defaultRenderer before rendering blocks.',
    ),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    targets_file: Path | None = TARGETS_FILE_OPTION,
    paths: list[Path] = _COMMON_PATHS_ARGUMENT,
) -> int:
    return run_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_paths,
        runner=mermaid_rendering.run,
    )


@app.command(name='sphinx-mermaid-artifacts')
def _sphinx_mermaid_artifacts(
    ctx: typer.Context,
    html_root: str = typer.Option(
        str(sphinx_mermaid_artifacts_runtime.DEFAULT_HTML_ROOT),
        '--html-root',
        help='Built Sphinx HTML output directory to scan.',
    ),
    *,
    require_svg: bool = true_option(
        '--require-svg/--allow-no-svg',
        help='Require at least one published Mermaid SVG reference in the built HTML.',
    ),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(locals(), runner=sphinx_mermaid_artifacts_runtime.run)


@app.command(name='doc-metrics')
def _doc_metrics(
    paths: list[Path] = _METRICS_PATHS_ARGUMENT,
    *,
    json_output: bool = json_option(help_text='Emit JSON instead of text summary.'),
) -> int:
    return doc_metrics_runtime.run_doc_metrics(paths=paths, json_output=json_output)


@app.command(name='no-cjk')
def _no_cjk(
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
        runner=corpus_no_cjk.run,
    )


@app.command(name='doc-size')
def _doc_size(
    ctx: typer.Context,
    jobs: int = typer.Option(0, '--jobs', '-j', help='Parallel worker count (0 = policy default).'),
    *,
    fail_on_warnings: bool = false_option(
        '--fail-on-warnings',
        help='Treat soft-limit warnings as failures.',
    ),
    warn_only: bool = false_option('--warn-only', help='Report without failing.'),
    paths: list[Path] = _COMMON_PATHS_ARGUMENT,
    targets_file: Path | None = TARGETS_FILE_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_paths,
        runner=corpus_size.run,
    )


@app.command(name='doc-uniqueness')
def _doc_uniqueness(
    ctx: typer.Context,
    root: str = typer.Option(
        corpus_uniqueness.DEFAULT_ROOT,
        '--root',
        help='Root directory to scan.',
    ),
    threshold: float = typer.Option(
        corpus_uniqueness.DEFAULT_THRESHOLD,
        '--threshold',
        help='Near-duplicate ratio threshold (0-1).',
    ),
    *,
    warn_only: bool = false_option('--warn-only', help='Report without failing.'),
    max_pairs: int = typer.Option(
        corpus_uniqueness.DEFAULT_MAX_PAIRS,
        '--max-pairs',
        help='Maximum pair findings to report.',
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
        runner=corpus_uniqueness.run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _scan_surface(title: str) -> RuntimeNamespace:
    def _run_simple_scan(args: object) -> int:
        return scan_runtime.run_simple_scan(args, title=title)

    return RuntimeNamespace(run=_run_simple_scan)


# ============================================================================
# Module State
# ============================================================================

adr_code_links_validation = RuntimeNamespace(run=adr_code_links_runtime.run)
adr_metadata_validation = RuntimeNamespace(run=adr_metadata_runtime.run)
dec_code_links_validation = RuntimeNamespace(run=dec_code_links_runtime.run)
dec_metadata_validation = RuntimeNamespace(run=dec_metadata_runtime.run)
decision_integrity_validation = RuntimeNamespace(run=decision_integrity_runtime.run)
decision_conflicts_validation = RuntimeNamespace(run=decision_conflicts_runtime.run)
decision_artifacts_validation = RuntimeNamespace(run=decision_artifacts_runtime.run)
decision_family_symmetry_validation = RuntimeNamespace(run=decision_family_symmetry_runtime.run)
decision_boundary_validation = RuntimeNamespace(run=decision_boundary_runtime.run)
decision_version_guard_validation = RuntimeNamespace(run=decision_version_guard_runtime.run)
ssot_metadata_validation = _scan_surface('SSOT metadata')
superseded_adr_refs_validation = _scan_surface('Superseded ADR references')
version_history_validation = RuntimeNamespace(run=version_history_runtime.run)
markdown_conventions_validation = _scan_surface('Markdown conventions')
markdown_format_idempotence_runtime = _scan_surface('Markdown format idempotence')

# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)

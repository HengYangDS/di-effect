"""Package-owned governance-surface documentation checks.

Responsibility: expose the canonical CLI family for documentation governance checks.
Usage: invoke via ``di-effect docs check governance <command>``.
Boundary: CLI option binding plus thin dispatch; underlying analysis lives in package runtimes.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.docs.governance.integrity.contracts as governance_contracts
import di_effect_tooling.docs.governance.integrity.redirect_mapping_duplication as governance_redirect_mapping_duplication
import di_effect_tooling.docs.governance.integrity.structure_boundary as governance_structure_boundary
import di_effect_tooling.docs.governance.naming.filename_casing as governance_filename_casing
import di_effect_tooling.docs.governance.naming.naming as governance_naming
import di_effect_tooling.docs.governance.navigation.active_doc_links as governance_active_doc_links
import di_effect_tooling.docs.governance.navigation.guidelines_links as governance_guidelines_links
import di_effect_tooling.docs.governance.navigation.path_guidance as governance_path_guidance
import di_effect_tooling.docs.governance.registry.completeness as governance_registry_completeness
import di_effect_tooling.docs.governance.registry.machine_doc_schema as governance_machine_doc_schema
import di_effect_tooling.docs.governance.registry.orphans as governance_registry_orphans
import di_effect_tooling.docs.governance.registry.relation_integrity as governance_relation_integrity
import di_effect_tooling.docs.governance.registry.semantic_audit as governance_semantic_audit
import di_effect_tooling.docs.governance.registry.validation as governance_registry_validation
import di_effect_tooling.repo.docs.governance.registry.completeness as repo_registry_completeness
import di_effect_tooling.repo.docs.governance.registry.orphans as repo_registry_orphans
import di_effect_tooling.repo.docs.governance.registry.validation as repo_registry_validation
from di_effect_tooling.cli.runtime.command import run_prepared_command
from di_effect_tooling.cli.runtime.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime.contracts.changed_scope import BASE_OPTION
from di_effect_tooling.cli.runtime.contracts.changed_scope import HEAD_OPTION
from di_effect_tooling.cli.runtime.contracts.changed_scope import changed_only_option
from di_effect_tooling.cli.runtime.contracts.options import false_option
from di_effect_tooling.cli.runtime.contracts.targets import TARGETS_FILE_OPTION
from di_effect_tooling.cli.runtime.entrypoint import typer
from di_effect_tooling.cli.runtime.entrypoint import typer_app_main
from di_effect_tooling.repo.docs.governance.naming.defaults import DEFAULTS as DOC_NAMING_DEFAULTS
from di_effect_tooling.repo.python.target_files import apply_scoped_target_paths
from di_effect_tooling.repo.python.target_files import apply_scoped_target_strings

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run package-owned documentation governance checks.', add_completion=False)

_PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to scan.',
)

_MARKDOWN_PATHS_ARGUMENT = typer.Argument(
    None,
    help='Markdown files or directories to scan.',
)

_SCOPE_PATHS_ARGUMENT = typer.Argument(
    None,
    help='Repo-relative files or directories to use for scope selection.',
)

_ZONES_OPTION = typer.Option(
    None,
    '--zones',
    help='Documentation zones to scan.',
)


@app.command(name='filename-casing')
def _filename_casing(
    ctx: typer.Context,
    root: str = typer.Option('.', '--root', help='Repository root directory.'),
    paths: list[Path] = _MARKDOWN_PATHS_ARGUMENT,
    targets_file: Path | None = TARGETS_FILE_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_paths,
        runner=governance_filename_casing.run,
    )


@app.command(name='naming')
def _naming(
    ctx: typer.Context,
    root: str = typer.Option(
        DOC_NAMING_DEFAULTS.governed_root,
        '--root',
        help='Root directory to scan.',
    ),
    paths: list[Path] = _MARKDOWN_PATHS_ARGUMENT,
    targets_file: Path | None = TARGETS_FILE_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_paths,
        runner=governance_naming.run,
    )


@app.command(name='path-guidance')
def _path_guidance(
    ctx: typer.Context,
    paths: list[Path] = _MARKDOWN_PATHS_ARGUMENT,
    targets_file: Path | None = TARGETS_FILE_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_paths,
        runner=governance_path_guidance.run,
    )


@app.command(name='contracts')
def _contracts(
    ctx: typer.Context,
    root: str = typer.Option(governance_contracts.DEFAULT_ROOT, '--root', help='Scan root.'),
    contracts: str = typer.Option(
        governance_contracts.DEFAULT_CONTRACTS,
        '--contracts',
        help='Contracts TOML path.',
    ),
    *,
    warn_only: bool = false_option('--warn-only', help='Report findings without failing.'),
    paths: list[Path] = _PATHS_ARGUMENT,
    targets_file: Path | None = TARGETS_FILE_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_paths,
        runner=governance_contracts.run,
    )


@app.command(name='structure-boundaries')
def _structure_boundaries(
    ctx: typer.Context,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(locals(), runner=governance_structure_boundary.run)


@app.command(name='guidelines-links')
def _guidelines_links(
    ctx: typer.Context,
    paths: list[Path] = _MARKDOWN_PATHS_ARGUMENT,
    root: str = typer.Option('.', '--root', help='Repo root to scan.'),
    *,
    include_var: bool = false_option(
        '--include-var',
        help='Include var/ in scan (default: false).',
    ),
    targets_file: Path | None = TARGETS_FILE_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_paths,
        runner=governance_guidelines_links.run,
    )


@app.command(
    name='redirect-mapping-duplication',
    help='Run the redirect-mapping duplication check.',
)
def _redirect_mapping_duplication(
    ctx: typer.Context,
    *,
    changed_only: bool = changed_only_option('Scope to changed relevant files.'),
    base: str | None = BASE_OPTION,
    head: str | None = HEAD_OPTION,
    redirects: str = typer.Option(
        governance_redirect_mapping_duplication.DEFAULT_REDIRECTS_PATH,
        '--redirects',
        help='Redirects SSOT path.',
    ),
    paths: list[str] = _SCOPE_PATHS_ARGUMENT,
    targets_file: Path | None = TARGETS_FILE_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_strings,
        runner=governance_redirect_mapping_duplication.run,
    )


@app.command(name='registry-completeness')
def _registry_completeness(
    ctx: typer.Context,
    registry: str = typer.Option(
        repo_registry_completeness.DEFAULT_REGISTRY.as_posix(),
        '--registry',
        help='Path to registry TOML.',
    ),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(locals(), runner=governance_registry_completeness.run)


@app.command(name='registry-orphans')
def _registry_orphans(
    ctx: typer.Context,
    registry: str = typer.Option(
        repo_registry_orphans.DEFAULT_REGISTRY,
        '--registry',
        help='Path to registry TOML.',
    ),
    zones: list[str] | None = _ZONES_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(locals(), runner=governance_registry_orphans.run)


@app.command(name='registry-validation')
def _registry_validation(
    ctx: typer.Context,
    root: str = typer.Option(
        str(repo_registry_validation.DEFAULT_ROOT),
        '--root',
        help='Root directory to scan.',
    ),
    registry: str = typer.Option(
        str(repo_registry_validation.DEFAULT_REGISTRY),
        '--registry',
        help='Registry file path.',
    ),
    paths: list[Path] = _MARKDOWN_PATHS_ARGUMENT,
    targets_file: Path | None = TARGETS_FILE_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_paths,
        runner=governance_registry_validation.run,
    )


@app.command(name='machine-doc-schema')
def _machine_doc_schema(
    ctx: typer.Context,
    registry: str = typer.Option(
        governance_machine_doc_schema.MACHINE_DOC_SCHEMA_DEFAULT_REGISTRY.as_posix(),
        '--registry',
        help='Path to registry TOML.',
    ),
    schema_dir: str = typer.Option(
        governance_machine_doc_schema.MACHINE_DOC_SCHEMA_DEFAULT_SCHEMA_DIR.as_posix(),
        '--schema-dir',
        help='Path to schema directory.',
    ),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(locals(), runner=governance_machine_doc_schema.run)


@app.command(name='relation-integrity')
def _relation_integrity(
    ctx: typer.Context,
    registry: str = typer.Option(
        governance_relation_integrity.DEFAULT_REGISTRY.as_posix(),
        '--registry',
        help='Path to registry TOML.',
    ),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(locals(), runner=governance_relation_integrity.run)


@app.command(name='semantic-audit')
def _semantic_audit(
    ctx: typer.Context,
    registry: str = typer.Option(
        governance_semantic_audit.DEFAULT_REGISTRY.as_posix(),
        '--registry',
        help='Path to registry TOML.',
    ),
    governance_config: str = typer.Option(
        governance_semantic_audit.DEFAULT_GOVERNANCE.as_posix(),
        '--governance-config',
        help='Docs governance policy path.',
    ),
    report: str = typer.Option(
        governance_semantic_audit.DEFAULT_REPORT.as_posix(),
        '--report',
        help='Semantic audit report output path.',
    ),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(locals(), runner=governance_semantic_audit.run)


@app.command(name='active-doc-links')
def _active_doc_links(
    ctx: typer.Context,
    paths: list[Path] = _MARKDOWN_PATHS_ARGUMENT,
    targets_file: Path | None = TARGETS_FILE_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_paths,
        runner=governance_active_doc_links.run,
    )


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)

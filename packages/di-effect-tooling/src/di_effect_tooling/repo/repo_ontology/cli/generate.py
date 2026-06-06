"""Repo ontology generation CLI.

Responsibility: expose package-owned generation of RepoOS compiled-view artifacts.
Usage: invoke via ``di-effect repo ontology generate`` or focused package CLI tests.
Boundary: CLI option binding and host-env delegation only; generation logic lives in runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from pathlib import Path

from di_effect_core.runtime.clock.protocol import Clock
from di_effect_core.runtime.clock.system import system_clock
from di_effect_stdlib.runtime.time import format_utc_timestamp
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.host_env.runtime.reexec import maybe_reexec_module_in_host_env
from di_effect_tooling.repo.repo_ontology.generation import DEFAULT_OUTPUT_JSON
from di_effect_tooling.repo.repo_ontology.generation import DEFAULT_OUTPUT_MD
from di_effect_tooling.repo.repo_ontology.generation import build_repo_ontology_markdown
from di_effect_tooling.repo.repo_ontology.generation import build_repo_ontology_payload
from di_effect_tooling.repo.repo_ontology.generation import check_repo_ontology_artifacts
from di_effect_tooling.repo.repo_ontology.generation import write_repo_ontology_artifacts
from di_effect_tooling.repo.runtime.arguments.access import namespace_bool
from di_effect_tooling.repo.runtime.arguments.access import namespace_optional_str
from di_effect_tooling.repo.runtime.arguments.access import namespace_path
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_MODULE_NAME = 'di_effect_tooling.repo.repo_ontology.cli.generate'
_REEXEC_ENV = 'DI_EFFECT_REPO_ONTOLOGY_GENERATE_REEXEC'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Generate RepoOS compiled view artifacts.', add_completion=False)

OUTPUT_OPTION = typer.Option(
    DEFAULT_OUTPUT_JSON,
    '--output',
    help='Output JSON artifact path.',
)

OUTPUT_MD_OPTION = typer.Option(
    DEFAULT_OUTPUT_MD,
    '--output-md',
    help='Output Markdown summary path.',
)

CHECK_OPTION = check_option(
    help_text='Check that existing RepoOS artifacts are up to date.',
)


@app.command()
def run(
    ctx: typer.Context,
    output: Path = OUTPUT_OPTION,
    output_md: Path = OUTPUT_MD_OPTION,
    check: bool = CHECK_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Generate RepoOS JSON and Markdown artifacts."""
    return run_local_prepared_command(locals(), runner=_run)


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: RuntimeNamespace, *, clock: Clock | None = None) -> int:
    root = repo_root()
    reexec_exit_code = maybe_reexec_module_in_host_env(
        _MODULE_NAME,
        _build_reexec_argv(args),
        root=root,
        reexec_env=_REEXEC_ENV,
    )
    if reexec_exit_code is not None:
        return reexec_exit_code
    output = namespace_path(args, 'output')
    output_md = namespace_path(args, 'output_md')
    active_clock = system_clock() if clock is None else clock
    payload = build_repo_ontology_payload(
        root,
        generated_at_utc=format_utc_timestamp(active_clock.utc_now()),
    )
    markdown = build_repo_ontology_markdown(
        payload,
        root=root,
        output_md=output_md,
    )
    if namespace_bool(args, 'check'):
        return check_repo_ontology_artifacts(
            payload=payload,
            markdown=markdown,
            output_json=output,
            output_md=output_md,
            root=root,
        )
    write_repo_ontology_artifacts(
        payload=payload,
        markdown=markdown,
        output_json=output,
        output_md=output_md,
        root=root,
    )
    emit_line(f'RepoOS ontology generated: json={output} md={output_md}')
    return 0


def _build_reexec_argv(args: RuntimeNamespace) -> Sequence[str]:
    tokens: list[str] = []
    output = namespace_path(args, 'output')
    output_md = namespace_path(args, 'output_md')
    if output != DEFAULT_OUTPUT_JSON:
        tokens.extend(['--output', str(output)])
    if output_md != DEFAULT_OUTPUT_MD:
        tokens.extend(['--output-md', str(output_md)])
    if namespace_bool(args, 'check'):
        tokens.append('--check')
    config_path = namespace_optional_str(args, 'config_path')
    if config_path:
        tokens.extend(['--config', config_path])
    config_section = namespace_optional_str(args, 'config_section')
    if config_section:
        tokens.extend(['--config-section', config_section])
    if namespace_bool(args, 'log_json'):
        tokens.append('--log-json')
    return tuple(tokens)


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)

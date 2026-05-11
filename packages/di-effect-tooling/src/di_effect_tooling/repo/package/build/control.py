"""Package-owned tracked package-build CLI and runtime.

Responsibility: expose the canonical package-build CLI,
select tracked packages, run build execution, and publish the build manifest.
Usage: invoke via the registered package-build command
or call `run(args)` from package workflows/tests.
Boundary: CLI binding plus build orchestration only.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Optional

from di_effect_stdlib.io.paths import format_path
from di_effect_tooling.cli.metadata.package import collect_package_records_or_raise_cli_error
from di_effect_tooling.cli.metadata.package import resolve_package_records_or_raise_cli_error
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import CLIError
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.artifact_defaults import PACKAGE_ARTIFACTS_ROOT
from di_effect_tooling.repo.package.build.execution import build_package
from di_effect_tooling.repo.package.build.manifest import write_build_manifest
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_OUTPUT_ROOT = PACKAGE_ARTIFACTS_ROOT

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Build package wheel/sdist artifacts into the canonical artifact root.',
    add_completion=False,
)

PACKAGE_OPTION = typer.Option(
    None,
    '--package',
    '-p',
    help='Package name or package directory (repeatable). Defaults to all tracked packages.',
)


@app.command('run')
def command(
    ctx: typer.Context,
    package: Optional[List[str]] = PACKAGE_OPTION,
    out_dir: str = typer.Option(
        DEFAULT_OUTPUT_ROOT,
        '--out-dir',
        help='Artifact root directory for built package outputs.',
    ),
    clean: bool = typer.Option(
        True,
        '--clean/--no-clean',
        help='Clean each selected package artifact directory before building.',
    ),
    sdist: bool = typer.Option(
        True,
        '--sdist/--no-sdist',
        help='Build source distributions.',
    ),
    wheel: bool = typer.Option(
        True,
        '--wheel/--no-wheel',
        help='Build wheel distributions.',
    ),
    no_isolation: bool = typer.Option(
        False,
        '--no-isolation',
        help='Disable build isolation when the active interpreter already has the backend runtime.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Build tracked package artifacts."""
    return run_local_prepared_command(
        locals(),
        overrides={'package': package or []},
        runner=run,
    )


# ============================================================================
# Public API
# ============================================================================


def run(args) -> int:
    """Run the tracked package build workflow."""
    if not bool(getattr(args, 'sdist', False)) and not bool(getattr(args, 'wheel', False)):
        raise CLIError(
            'select at least one package build target',
            exit_code=2,
            hint='pass --sdist, --wheel, or omit both flags to build wheel + sdist',
        )

    root = repo_root()
    packages = collect_package_records_or_raise_cli_error(
        root=root,
        message_prefix='package metadata load failed',
    )
    targets = resolve_package_records_or_raise_cli_error(
        packages,
        list(getattr(args, 'package', []) or []),
        message_prefix='package selection failed',
    )
    output_root = (root / str(getattr(args, 'out_dir', DEFAULT_OUTPUT_ROOT))).resolve()
    output_root.mkdir(parents=True, exist_ok=True)

    entries: List[Dict[str, object]] = [
        build_package(
            root=root,
            package=package,
            output_root=output_root,
            clean=bool(getattr(args, 'clean', True)),
            sdist=bool(getattr(args, 'sdist', True)),
            wheel=bool(getattr(args, 'wheel', True)),
            no_isolation=bool(getattr(args, 'no_isolation', False)),
        )
        for package in targets
    ]
    manifest_path = write_build_manifest(
        root=root,
        output_root=output_root,
        entries=entries,
    )
    emit_line('Wrote {0}'.format(format_path(manifest_path, root)))
    return 0


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)

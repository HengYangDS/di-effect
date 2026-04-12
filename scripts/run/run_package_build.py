"""Build wheel and sdist artifacts for tracked packages into the canonical artifact root."""

# ============================================================================
# Imports
# ============================================================================

import shutil
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.package_metadata_runtime import (
    collect_package_records_or_raise_cli_error,
)
from di_effect_tooling.cli.package_metadata_runtime import (
    resolve_package_records_or_raise_cli_error,
)
from di_effect_tooling.cli.runtime import CLIError
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import build_module_command
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.package_artifact_defaults import PACKAGE_ARTIFACTS_ROOT
from di_effect_tooling.repo.package_catalog import PackageRecord
from di_effect_tooling.repo.paths.formatting import format_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

_DEFAULTS = SimpleNamespace(
    out_dir=PACKAGE_ARTIFACTS_ROOT,
    clean=True,
    sdist=True,
    wheel=True,
    no_isolation=False,
)

ARTIFACT_PATTERNS = ('*.whl', '*.tar.gz')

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


@app.command()
def run(
    ctx: typer.Context,
    package: Optional[List[str]] = PACKAGE_OPTION,
    out_dir: str = typer.Option(
        _DEFAULTS.out_dir,
        '--out-dir',
        help='Artifact root directory for built package outputs.',
    ),
    clean: bool = typer.Option(
        _DEFAULTS.clean,
        '--clean/--no-clean',
        help='Clean each selected package artifact directory before building.',
    ),
    sdist: bool = typer.Option(
        _DEFAULTS.sdist,
        '--sdist/--no-sdist',
        help='Build source distributions.',
    ),
    wheel: bool = typer.Option(
        _DEFAULTS.wheel,
        '--wheel/--no-wheel',
        help='Build wheel distributions.',
    ),
    no_isolation: bool = typer.Option(
        _DEFAULTS.no_isolation,
        '--no-isolation',
        help='Disable build isolation when the active interpreter already has the backend runtime.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        package=package or [],
        out_dir=out_dir,
        clean=clean,
        sdist=sdist,
        wheel=wheel,
        no_isolation=no_isolation,
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _build_command(
    package_dir: Path,
    output_dir: Path,
    *,
    sdist: bool,
    wheel: bool,
    no_isolation: bool,
) -> List[str]:
    """Return the standard package build command."""
    command = build_module_command('build')
    command.extend(['--outdir', str(output_dir)])
    if no_isolation:
        command.append('--no-isolation')
    if sdist:
        command.append('--sdist')
    if wheel:
        command.append('--wheel')
    command.append(str(package_dir))
    return command


def _collect_artifacts(output_dir: Path) -> List[Path]:
    """Collect built package artifacts from one package output directory."""
    artifacts: List[Path] = []
    for pattern in ARTIFACT_PATTERNS:
        artifacts.extend(sorted(output_dir.glob(pattern)))
    return sorted(artifacts)


def _manifest_path(output_root: Path) -> Path:
    """Return the manifest path for one build invocation."""
    return output_root / 'build_manifest.json'


def _write_manifest(
    *,
    root: Path,
    output_root: Path,
    entries: List[Dict[str, object]],
) -> Path:
    """Write a deterministic package build manifest."""
    manifest_path = _manifest_path(output_root)
    payload = {
        'artifact_root': format_path(output_root, root),
        'packages': entries,
    }
    write_json_document(
        manifest_path,
        payload,
        indent=2,
        sort_keys=True,
        encoding='utf-8',
        newline='\n',
        ensure_parent=True,
    )
    return manifest_path


def _build_package(  # noqa: PLR0913
    root: Path,
    package: PackageRecord,
    *,
    output_root: Path,
    clean: bool,
    sdist: bool,
    wheel: bool,
    no_isolation: bool,
) -> Dict[str, object]:
    """Build one tracked package and return its manifest entry."""
    output_dir = output_root / package.directory_name
    if clean and output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    command = _build_command(
        package.directory,
        output_dir,
        sdist=sdist,
        wheel=wheel,
        no_isolation=no_isolation,
    )
    result = run_command(command, cwd=root, capture_output=True)
    if result.returncode != 0:
        issue = (result.stderr or result.stdout or '').strip().splitlines()
        detail = issue[-1] if issue else 'package build failed'
        message = 'package build failed for {0}: {1}'.format(package.name, detail)
        raise CLIError(
            message,
            hint=(
                'repair the active interpreter with '
                '"python -m scripts.checks.check_dev_toolchain_runtime --repair" '
                'and retry the build'
            ),
        )

    artifacts = _collect_artifacts(output_dir)
    if not artifacts:
        message = 'package build completed without artifacts for {0}'.format(package.name)
        raise CLIError(
            message,
            hint='check package metadata/build targets and retry the build',
        )

    emit_line(
        'Built {0}: {1} artifact(s) -> {2}'.format(
            package.name,
            len(artifacts),
            format_path(output_dir, root),
        )
    )
    return {
        'package_dir': format_path(package.directory, root),
        'package_name': package.name,
        'artifacts': [format_path(path, root) for path in artifacts],
        'artifact_dir': format_path(output_dir, root),
    }


def _run(args) -> int:
    """Run the build workflow."""
    if not args.sdist and not args.wheel:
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
        args.package,
        message_prefix='package selection failed',
    )
    output_root = (root / args.out_dir).resolve()
    output_root.mkdir(parents=True, exist_ok=True)

    entries = [
        _build_package(
            root,
            package,
            output_root=output_root,
            clean=args.clean,
            sdist=args.sdist,
            wheel=args.wheel,
            no_isolation=args.no_isolation,
        )
        for package in targets
    ]
    manifest_path = _write_manifest(root=root, output_root=output_root, entries=entries)
    emit_line('Wrote {0}'.format(format_path(manifest_path, root)))
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

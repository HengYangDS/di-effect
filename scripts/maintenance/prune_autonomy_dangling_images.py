"""List/prune dangling Docker images for the autonomy compose project."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import find_executable
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.policy_loader import load_toml_pkgdata_profile_strict
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.tool_stack_compose_metadata import autonomy_gate_image
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_COMPOSE_PROJECT_NAME

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_PROFILE_ENV = 'DI_EFFECT_PRUNE_AUTONOMY_DANGLING_IMAGES_PROFILE_PATH'
_PROFILE_DEFAULT_REL = Path('.config/tooling/automation/prune_autonomy_dangling_images.toml')
_PROFILE_PKGDATA_REL = (
    'pkgdata',
    'profiles',
    'automation',
    'prune_autonomy_dangling_images.toml',
)
VALID_MODES = frozenset({'list', 'prune'})

_PROFILE = load_toml_pkgdata_profile_strict(
    package='di_effect_tooling',
    pkgdata_rel=_PROFILE_PKGDATA_REL,
    default_rel=_PROFILE_DEFAULT_REL,
    env_key=_PROFILE_ENV,
)


def _optional_profile_text(value: object) -> Optional[str]:
    """Normalize one profile string field to ``None`` when blank."""
    text = str(value or '').strip()
    return text or None


_DEFAULTS = SimpleNamespace(
    mode=str(_PROFILE['defaults']['mode']),
    project_name=_optional_profile_text(_PROFILE['defaults']['project_name'])
    or AUTONOMY_COMPOSE_PROJECT_NAME,
    runtime_image=_optional_profile_text(_PROFILE['defaults']['runtime_image'])
    or autonomy_gate_image(),
    fail_on_error=bool(_PROFILE['defaults']['fail_on_error']),
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='List/prune autonomy dangling images (label-scoped by compose project).',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    mode: str = typer.Option(_DEFAULTS.mode, '--mode', help='Mode: list|prune.'),
    project_name: str = typer.Option(_DEFAULTS.project_name, '--project-name'),
    runtime_image: str = typer.Option(_DEFAULTS.runtime_image, '--runtime-image'),
    fail_on_error: bool = typer.Option(
        _DEFAULTS.fail_on_error,
        '--fail-on-error/--no-fail-on-error',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run list/prune operation for autonomy images."""
    args = SimpleNamespace(
        mode=mode,
        project_name=project_name,
        runtime_image=runtime_image,
        fail_on_error=fail_on_error,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Dispatch image list/prune action."""
    mode = str(args.mode).strip().lower()
    if mode not in VALID_MODES:
        raise typer.BadParameter('mode must be one of: list, prune')
    if not find_executable('docker'):
        emit_line('docker CLI not found; skipping image hygiene.')
        return 1 if bool(args.fail_on_error) else 0

    if mode == 'list':
        return _list_images(
            project_name=str(args.project_name).strip(),
            runtime_image=str(args.runtime_image).strip(),
            fail_on_error=bool(args.fail_on_error),
        )
    return _prune_images(
        project_name=str(args.project_name).strip(),
        fail_on_error=bool(args.fail_on_error),
    )


def _list_images(*, project_name: str, runtime_image: str, fail_on_error: bool) -> int:
    """List runtime tag, project-labeled images, and dangling candidates."""
    root = repo_root()
    rows = [
        (
            'runtime-image-tag',
            [
                'docker',
                'image',
                'ls',
                runtime_image,
                '--format',
                '{{.Repository}}\t{{.Tag}}\t{{.ID}}\t{{.CreatedSince}}\t{{.Size}}',
            ],
        ),
        (
            'compose-project-images',
            [
                'docker',
                'image',
                'ls',
                '--filter',
                f'label=com.docker.compose.project={project_name}',
                '--format',
                '{{.Repository}}\t{{.Tag}}\t{{.ID}}\t{{.CreatedSince}}\t{{.Size}}',
            ],
        ),
        (
            'compose-project-dangling',
            [
                'docker',
                'image',
                'ls',
                '--filter',
                'dangling=true',
                '--filter',
                f'label=com.docker.compose.project={project_name}',
                '--format',
                '{{.ID}}\t{{.CreatedSince}}\t{{.Size}}',
            ],
        ),
    ]
    errors: List[str] = []
    for label, command in rows:
        result = _safe_run(command, cwd=root)
        if int(result.get('returncode', 1)) != 0:
            message = str(result.get('stderr') or result.get('stdout') or '').strip()
            errors.append(f'{label}: {message}')
            emit_line(f'[{label}] ERROR: {message}')
            continue
        output = str(result.get('stdout') or '').strip()
        emit_line(f'[{label}]')
        emit_line(output if output else '(empty)')
    if errors and fail_on_error:
        return 1
    return 0


def _prune_images(*, project_name: str, fail_on_error: bool) -> int:
    """Prune dangling images scoped to compose project label."""
    root = repo_root()
    command = [
        'docker',
        'image',
        'prune',
        '-f',
        '--filter',
        'dangling=true',
        '--filter',
        f'label=com.docker.compose.project={project_name}',
    ]
    result = _safe_run(command, cwd=root)
    code = int(result.get('returncode', 1))
    output = str(result.get('stdout') or result.get('stderr') or '').strip()
    if code != 0:
        emit_line(f'[prune] ERROR: {output}')
        return 1 if fail_on_error else 0
    emit_line('[prune] ' + (output if output else 'no dangling images matched filter'))
    return 0


def _safe_run(command: List[str], *, cwd: Path) -> Dict[str, object]:
    """Run a command and normalize output payload."""
    result = run_command(
        command,
        cwd=cwd,
        capture_output=True,
        check=False,
    )
    return {
        'returncode': int(result.returncode),
        'stdout': str(result.stdout or ''),
        'stderr': str(result.stderr or ''),
    }


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

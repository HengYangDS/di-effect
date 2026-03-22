"""Sync tools environment local layout from the template while preserving local overrides."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import TOOLS_ENV_EXAMPLE_REL
from di_effect_tooling.repo.env import TOOLS_ENV_LOCAL_REL
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_EXAMPLE_FILE = TOOLS_ENV_EXAMPLE_REL
DEFAULT_LOCAL_FILE = TOOLS_ENV_LOCAL_REL
LOCAL_TITLE = '# Tools Environment Local (gitignored)'
ENV_LINE_RE = re.compile(r'^([A-Z0-9_]+)=(.*)$')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Sync tools environment local structure from template while preserving local overrides.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    example_file: str = typer.Option(
        DEFAULT_EXAMPLE_FILE,
        '--example-file',
        help='Template env file path.',
    ),
    local_file: str = typer.Option(
        DEFAULT_LOCAL_FILE,
        '--local-file',
        help='Local env file path.',
    ),
    apply: bool = typer.Option(
        False,
        '--apply',
        help='Write aligned content to local env file.',
    ),
    check: bool = typer.Option(
        False,
        '--check',
        help='Return non-zero when drift is detected.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = SimpleNamespace(
        example_file=example_file,
        local_file=local_file,
        apply=apply,
        check=check,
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
    """Execute env sync flow."""
    root = repo_root()
    example_path = (root / str(args.example_file)).resolve()
    local_path = (root / str(args.local_file)).resolve()

    if not example_path.is_file():
        emit_line(f'Example env file not found: {example_path}')
        return 1

    example_text = read_text(example_path, encoding='utf-8-sig')
    local_text = read_text(local_path, encoding='utf-8-sig') if local_path.is_file() else ''

    planned_text, metrics = _build_local_text(
        example_text=example_text,
        local_text=local_text,
    )
    drift = planned_text != local_text

    emit_line(
        'Tools env sync metrics: keys={0} replaced={1} dropped_extras={2} drift={3}'.format(
            metrics['keys'],
            metrics['replaced'],
            metrics['dropped_extras'],
            'yes' if drift else 'no',
        )
    )
    if metrics['extras']:
        emit_line('Dropped extra local keys not present in template:')
        for key in metrics['extras']:
            emit_line(f'- {key}')

    if not drift:
        emit_line('No changes needed; local env is already aligned.')
        return 0

    if not args.apply:
        emit_line('Drift detected. Re-run with --apply to rewrite local env.')
        return 1 if bool(args.check) else 0

    local_path.parent.mkdir(parents=True, exist_ok=True)
    write_text(local_path, planned_text, encoding='utf-8', newline='\n')
    emit_line(f'Aligned local env written: {local_path}')
    return 0


def _build_local_text(*, example_text: str, local_text: str) -> tuple:
    """Render local env from template structure while preserving local values."""
    example_lines = example_text.splitlines()
    local_values = _parse_env_values(local_text.splitlines())
    rendered_lines: List[str] = []

    replaced = 0
    template_keys: List[str] = []
    for line in example_lines:
        match = ENV_LINE_RE.match(line)
        if not match:
            rendered_lines.append(line)
            continue
        key = match.group(1)
        default_value = match.group(2)
        value = local_values.get(key, default_value)
        if key in local_values and value != default_value:
            replaced += 1
        template_keys.append(key)
        rendered_lines.append(f'{key}={value}')

    if len(rendered_lines) > 1:
        rendered_lines[1] = LOCAL_TITLE

    extras = sorted(key for key in local_values if key not in set(template_keys))
    rendered_text = '\n'.join(rendered_lines).rstrip('\n') + '\n'
    metrics = {
        'keys': len(template_keys),
        'replaced': replaced,
        'dropped_extras': len(extras),
        'extras': extras,
    }
    return rendered_text, metrics


def _parse_env_values(lines: Sequence[str]) -> Dict[str, str]:
    """Parse KEY=VALUE lines from local env."""
    values: Dict[str, str] = {}
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        match = ENV_LINE_RE.match(line)
        if match:
            values[match.group(1)] = match.group(2)
    return values


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

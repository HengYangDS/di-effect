"""Run markdownlint-cli2 against Markdown files."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set

from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._lint_paths import MARKDOWNLINT_CONFIG
from scripts._shared._logging import emit_line
from scripts._shared._script_utils import normalize_path
from scripts._shared._script_utils import repo_root
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

DEFAULT_CONFIG = MARKDOWNLINT_CONFIG

# ============================================================================
# CLI
# ============================================================================

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to lint (defaults to config globs).',
)

LINT_CONFIG_OPTION = typer.Option(
    str(DEFAULT_CONFIG),
    '--lint-config',
    help='Config file path for markdownlint-cli2.',
)

app = typer.Typer(help='Run markdownlint-cli2 for the repo.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    config: str = LINT_CONFIG_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    args = SimpleNamespace(config=config, paths=paths)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = repo_root()
    config_path = normalize_path(Path(args.config), root)
    if not config_path.exists():
        emit_line(f'Config file not found: {config_path}', file=sys.stderr)
        return 2
    normalized_paths = [normalize_path(path, root) for path in args.paths] if args.paths else []
    if normalized_paths:
        normalized_paths = _expand_paths(normalized_paths)
    return _run_markdownlint(config_path, normalized_paths, root)


# ============================================================================
# Helpers
# ============================================================================


def _probe_command(cmd: Sequence[str]) -> bool:
    try:
        result = subprocess.run(
            [*cmd, '--version'],
            check=False,
            capture_output=True,
            text=True,
        )
    except OSError:
        return False
    return result.returncode == 0


def _wrap_cmd(exe: str) -> Sequence[str]:
    if sys.platform.startswith('win') and exe.lower().endswith(('.cmd', '.bat')):
        return ['cmd', '/c', exe]
    return [exe]


def _select_command() -> Sequence[str]:
    cli = shutil.which('markdownlint-cli2')
    if cli:
        return _wrap_cmd(cli)
    npx = shutil.which('npx')
    if npx:
        cmd = _wrap_cmd(npx)
        return [*cmd, '--yes', 'markdownlint-cli2']
    emit_line(
        'markdownlint-cli2 is not available. Install it with npm or ensure npx can fetch it.',
        file=sys.stderr,
    )
    raise SystemExit(1)


def _expand_paths(paths: List[Path]) -> List[Path]:
    expanded: List[Path] = []
    seen: Set[Path] = set()
    for path in paths:
        if path.is_dir():
            for md_path in path.rglob('*.md'):
                if md_path not in seen:
                    seen.add(md_path)
                    expanded.append(md_path)
            continue
        if path.suffix.lower() != '.md':
            continue
        if path not in seen:
            seen.add(path)
            expanded.append(path)
    return expanded


def _run_markdownlint(config_path: Path, paths: List[Path], root: Path) -> int:
    cmd = list(_select_command())
    cmd.extend(['--config', str(config_path)])
    if paths:
        rel_paths = []
        for path in paths:
            normalized = path if path.is_absolute() else root / path
            rel_paths.append(normalized.relative_to(root).as_posix())
        cmd.extend(rel_paths)
    result = subprocess.run(cmd, cwd=str(root), check=False)
    return result.returncode


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

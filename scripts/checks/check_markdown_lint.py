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

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from di_effect_stdlib.text.paths import iter_text_paths
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._lint_paths import MARKDOWNLINT_CONFIG
from scripts._shared._script_utils import normalize_path
from scripts._shared._script_utils import repo_root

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
    if args.paths:
        md_paths = iter_text_paths(root, args.paths, suffixes=('.md',))
        if not md_paths:
            emit_line('No markdown files to check.')
            return 0
        scoped_config = _write_scoped_config(config_path, md_paths, root)
        return _run_markdownlint(scoped_config, [], root)
    return _run_markdownlint(config_path, [], root)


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


def _normalize_scoped_paths(paths: List[Path], root: Path) -> List[str]:
    rel_paths: List[str] = []
    seen = set()
    for path in paths:
        normalized = path if path.is_absolute() else root / path
        try:
            rel = normalized.resolve().relative_to(root).as_posix()
        except ValueError:
            rel = str(normalized)
        if rel in seen:
            continue
        seen.add(rel)
        rel_paths.append(rel)
    return rel_paths


def _replace_globs_section(config_text: str, globs: List[str]) -> str:  # noqa: C901
    lines = config_text.splitlines()
    new_lines: List[str] = []
    in_globs = False
    found = False
    for line in lines:
        stripped = line.strip()
        if not in_globs and stripped == 'globs:':
            found = True
            in_globs = True
            new_lines.append('globs:')
            for glob in globs:
                new_lines.append(f'  - "{glob}"')
            continue
        if in_globs:
            if line.startswith(' ') and stripped.startswith('-'):
                continue
            if stripped == '':
                continue
            if line == line.lstrip():
                in_globs = False
                new_lines.append(line)
            continue
        new_lines.append(line)
    if not found:
        if new_lines and new_lines[-1].strip():
            new_lines.append('')
        new_lines.append('globs:')
        for glob in globs:
            new_lines.append(f'  - "{glob}"')
    return '\n'.join(new_lines).rstrip() + '\n'


def _write_scoped_config(config_path: Path, md_paths: List[Path], root: Path) -> Path:
    scoped_dir = root / 'var' / 'tmp' / 'markdownlint'
    scoped_dir.mkdir(parents=True, exist_ok=True)
    scoped_config = scoped_dir / '.markdownlint-cli2.yaml'
    config_text = config_path.read_text(encoding='utf-8')
    globs = _normalize_scoped_paths(md_paths, root)
    scoped_text = _replace_globs_section(config_text, globs)
    scoped_config.write_text(scoped_text, encoding='utf-8', newline='\n')
    return scoped_config


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

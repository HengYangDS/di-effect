"""Check SSOT docs for CJK characters."""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.text.paths import iter_text_paths
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


ROOT = Path('docs/ssot')
CJK_RE = re.compile(r'[\u3400-\u4dbf\u4e00-\u9fff]')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Check SSOT docs for CJK characters.', add_completion=False)

_PATHS_ARG = typer.Argument(
    None,
    help='Markdown files or directories to scan.',
)


@app.command()
def run(
    ctx: typer.Context,
    paths: List[Path] = _PATHS_ARG,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(paths=paths)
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


def _resolve_root() -> Path:
    if ROOT.is_absolute():
        return ROOT
    return (repo_root() / ROOT).resolve()


def _collect_ssot_files(root: Path, raw_paths: List[Path]) -> List[Path]:
    candidates = iter_text_paths(repo_root(), raw_paths or [root], suffixes=('.md',))
    ssot_files: List[Path] = []
    for path in candidates:
        try:
            path.relative_to(root)
        except ValueError:
            continue
        ssot_files.append(path)
    return ssot_files


def _scan_files(paths: List[Path]) -> List[str]:
    errors: List[str] = []
    for path in sorted(paths):
        text = read_text(path, encoding='utf-8-sig')
        for idx, line in enumerate(text.splitlines(), 1):
            if CJK_RE.search(line):
                errors.append(f'{path}:{idx} contains CJK characters')
    return errors


def _run(args) -> int:
    root = _resolve_root()
    if not root.exists():
        emit_line('docs/ssot dir not found.', file=sys.stderr)
        return 2

    ssot_files = _collect_ssot_files(root, args.paths)
    if not ssot_files:
        emit_line('No SSOT markdown files to check.')
        return 0

    errors = _scan_files(ssot_files)
    if errors:
        for err in errors:
            emit_line(f'- {err}')
        emit_line('\nCJK check: FAIL')
        return 1

    emit_line('CJK check: PASS')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

"""Check CLI scripts for config option wiring."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._cli_inventory import iter_cli_scripts
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._logging import emit_line
from scripts._shared._script_utils import repo_root
from scripts._shared._text_io import read_text
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


REQUIRED_TOKENS = (
    'CONFIG_OPTION',
    'CONFIG_SECTION_OPTION',
    'LOG_JSON_OPTION',
    'apply_cli_options',
)
SCRIPT_PATH_TOKEN = 'script_path=Path(__file__)'
DOC_PATH = Path('docs/ssot/guides/reference/08_CLI_CONFIG_PRECEDENCE.md')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Check CLI config option wiring.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace()
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run()


# ============================================================================
# Helpers
# ============================================================================


def _missing_tokens(text: str) -> List[str]:
    """Return missing tokens."""
    missing = [token for token in REQUIRED_TOKENS if token not in text]
    if SCRIPT_PATH_TOKEN not in text:
        missing.append(SCRIPT_PATH_TOKEN)
    return missing


def _run() -> int:
    """Run."""
    root = repo_root()
    failures: List[str] = []

    doc_path = root / DOC_PATH
    if not doc_path.exists():
        failures.append('Missing CLI config doc: {0}'.format(DOC_PATH.as_posix()))

    for path in iter_cli_scripts(root):
        try:
            text = read_text(path, encoding='utf-8-sig')
        except OSError:
            continue
        missing = _missing_tokens(text)
        if missing:
            rel = path.relative_to(root).as_posix()
            failures.append('{0} missing: {1}'.format(rel, ', '.join(missing)))

    if failures:
        emit_line('CLI config wiring issues:')
        for message in failures:
            emit_line('- {0}'.format(message))
        return 1
    emit_line('CLI config wiring check passed.')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

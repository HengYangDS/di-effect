"""Check CLI scripts for config option wiring."""

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._cli_inventory import iter_cli_scripts  # noqa: E402
from scripts._shared._config import CONFIG_OPTION  # noqa: E402
from scripts._shared._config import CONFIG_SECTION_OPTION  # noqa: E402
from scripts._shared._config import LOG_JSON_OPTION  # noqa: E402
from scripts._shared._config import apply_cli_options  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402
from scripts._shared._typer import run_app  # noqa: E402
from scripts._shared._typer import typer  # noqa: E402

app = typer.Typer(help='Check CLI config option wiring.', add_completion=False)

REQUIRED_TOKENS = (
    'CONFIG_OPTION',
    'CONFIG_SECTION_OPTION',
    'LOG_JSON_OPTION',
    'apply_cli_options',
)
SCRIPT_PATH_TOKEN = 'script_path=Path(__file__)'
DOC_PATH = Path('docs/ssot/guides/reference/08_CLI_CONFIG_PRECEDENCE.md')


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


def _missing_tokens(text: str) -> List[str]:
    missing = [token for token in REQUIRED_TOKENS if token not in text]
    if SCRIPT_PATH_TOKEN not in text:
        missing.append(SCRIPT_PATH_TOKEN)
    return missing


def _run() -> int:
    root = repo_root()
    failures: List[str] = []

    doc_path = root / DOC_PATH
    if not doc_path.exists():
        failures.append('Missing CLI config doc: {0}'.format(DOC_PATH.as_posix()))

    for path in iter_cli_scripts(root):
        try:
            text = path.read_text(encoding='utf-8-sig')
        except OSError:
            continue
        missing = _missing_tokens(text)
        if missing:
            rel = path.relative_to(root).as_posix()
            failures.append('{0} missing: {1}'.format(rel, ', '.join(missing)))

    if failures:
        print('CLI config wiring issues:')
        for message in failures:
            print('- {0}'.format(message))
        return 1
    print('CLI config wiring check passed.')
    return 0


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

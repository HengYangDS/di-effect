"""Generate shell completion scripts for repo CLI apps."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import io
import os
import shutil
import subprocess
import sys
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Tuple

import click
from typer.main import get_command

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._cli_inventory import build_cli_inventory
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._script_utils import package_src_paths
from scripts._shared._script_utils import repo_root
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

app = typer.Typer(help='Generate shell completions for CLI apps.', add_completion=False)

OUTPUT_DIR_OPTION = typer.Option(
    'var/artifacts/completions', '--output-dir', help='Output directory.'
)
SHELLS_OPTION = typer.Option(
    None, '--shell', help='Shells to generate (repeat or comma-separated).'
)
CHECK_OPTION = typer.Option(False, '--check', help='Check without writing files.')

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)


SHELL_SUFFIXES = {
    'bash': 'bash',
    'zsh': 'zsh',
    'fish': 'fish',
    'powershell': 'ps1',
}

# ============================================================================
# Helpers
# ============================================================================


@app.command()
def run(
    ctx: typer.Context,
    output_dir: str = OUTPUT_DIR_OPTION,
    shells: Optional[List[str]] = SHELLS_OPTION,
    check: bool = CHECK_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(
        output_dir=output_dir,
        shells=shells,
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


def _normalize_shells(values: Optional[List[str]]) -> List[str]:
    """Normalize shells."""
    if not values:
        return sorted(SHELL_SUFFIXES.keys())
    tokens: List[str] = []
    for raw in values:
        if not raw:
            continue
        parts = [part.strip() for part in raw.split(',') if part.strip()]
        tokens.extend(parts)
    return sorted(set(tokens))


def _shell_available(shell: str) -> bool:
    """Internal helper for shell available."""
    if shell == 'bash':
        return _shell_command_ok('bash')
    if shell == 'zsh':
        return _shell_command_ok('zsh')
    if shell == 'fish':
        return _shell_command_ok('fish')
    if shell == 'powershell':
        return (
            os.name == 'nt'
            or shutil.which('pwsh') is not None
            or shutil.which('powershell') is not None
        )
    return False


def _shell_command_ok(command: str) -> bool:
    """Internal helper for shell command ok."""
    exe = shutil.which(command)
    if exe is None:
        return False
    try:
        result = subprocess.run(
            [exe, '--version'],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
    except OSError:
        return False
    return result.returncode == 0


def _sanitize_slug(value: str) -> str:
    """Internal helper for sanitize slug."""
    cleaned = value.replace('/', '-').replace('\\', '-').replace('.py', '')
    cleaned = cleaned.replace('_', '-')
    return cleaned.strip('-')


def _prog_name_from_entry(command: str, source: str) -> str:
    """Internal helper for prog name from entry."""
    if command.strip().startswith('di-effect'):
        return 'di-effect'
    return _sanitize_slug(source)


def _complete_var(prog_name: str) -> str:
    """Internal helper for complete var."""
    token = prog_name.replace('-', '_').upper()
    return f'_{token}_COMPLETE'


def _load_script_app(path: Path) -> object:
    """Load script app."""
    module_name = 'cli_' + _sanitize_slug(str(path))
    spec = importlib.util.spec_from_file_location(module_name, str(path))
    if spec is None or spec.loader is None:
        raise ImportError(f'Unable to load {path}')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    app = getattr(module, 'app', None)
    if app is None:
        raise AttributeError(f'{path} does not define app')
    return app


def _load_app(root: Path, command: str, source: str) -> object:
    """Load app."""
    if command.strip().startswith('di-effect'):
        from di_effect_cli import doctor as doctor_module

        return doctor_module._build_app()
    path = root / source
    return _load_script_app(path)


def _render_completion(app: object, shell: str, prog_name: str) -> str:
    """Internal helper for render completion."""
    command = get_command(app)
    complete_var = _complete_var(prog_name)
    buf = io.StringIO()
    with redirect_stdout(buf):
        click.shell_completion.shell_complete(
            command,
            {},
            prog_name,
            complete_var,
            f'{shell}_source',
        )
    return buf.getvalue()


def _write_file(path: Path, content: str) -> None:
    """Internal helper for write file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='\n') as handle:
        handle.write(content)


def _ensure_sys_path(root: Path) -> None:
    """Ensure sys path."""
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    for src_path in package_src_paths(root):
        src_str = str(src_path)
        if src_str not in sys.path:
            sys.path.insert(0, src_str)


def _resolve_shells(values: Optional[List[str]]) -> Tuple[Optional[List[str]], int]:
    """Resolve shells."""
    explicit = values is not None
    shells = _normalize_shells(values)
    invalid = [shell for shell in shells if shell not in SHELL_SUFFIXES]
    if invalid:
        print(f'Unsupported shells: {", ".join(sorted(invalid))}', file=sys.stderr)
        return None, 2
    if explicit:
        unavailable = [shell for shell in shells if not _shell_available(shell)]
        if unavailable:
            print(f'Shell not available: {", ".join(sorted(unavailable))}', file=sys.stderr)
            return None, 2
        return shells, 0
    available = [shell for shell in shells if _shell_available(shell)]
    if not available:
        print('No supported shells available for completion generation.', file=sys.stderr)
        return None, 2
    return available, 0


def _collect_completions(
    root: Path,
    entries,
    shells: List[str],
    output_root: Path,
) -> Tuple[List[Tuple[Path, str]], List[str]]:
    """Internal helper for collect completions."""
    pending: List[Tuple[Path, str]] = []
    errors: List[str] = []
    seen_prog_names: set = set()
    for entry in entries:
        prog_name = _prog_name_from_entry(entry.command, entry.source)
        if prog_name == 'di-effect' and prog_name in seen_prog_names:
            continue
        seen_prog_names.add(prog_name)
        try:
            app = _load_app(root, entry.command, entry.source)
        except (AttributeError, ImportError, OSError, TypeError, ValueError) as exc:
            errors.append(f'Failed to load {entry.command}: {exc}')
            continue

        for shell in shells:
            suffix = SHELL_SUFFIXES[shell]
            content = _render_completion(app, shell, prog_name)
            out_path = output_root / shell / f'{prog_name}.{suffix}'
            pending.append((out_path, content))
    return pending, errors


def _check_pending(pending: List[Tuple[Path, str]]) -> int:
    """Internal helper for check pending."""
    out_of_date = []
    for path, content in pending:
        try:
            existing = path.read_text(encoding='utf-8')
        except OSError:
            existing = None
        if existing != content:
            out_of_date.append(path)
    if out_of_date:
        print('Completion scripts are out of date:')
        for path in out_of_date:
            print(f'- {path}')
        return 1
    print('Completion scripts are up to date.')
    return 0


def _write_pending(pending: List[Tuple[Path, str]], output_root: Path) -> None:
    """Internal helper for write pending."""
    for path, content in pending:
        _write_file(path, content)
    print(f'Wrote {len(pending)} completion script(s) to {output_root}')


def _run(args) -> int:
    """Internal helper for run."""
    root = repo_root()
    _ensure_sys_path(root)
    shells, shell_code = _resolve_shells(args.shells)
    if shell_code != 0 or shells is None:
        return shell_code

    entries = build_cli_inventory(root)
    output_root = Path(args.output_dir)
    pending, errors = _collect_completions(root, entries, shells, output_root)

    if errors:
        print('Completion generation errors:')
        for message in errors:
            print(f'- {message}')
        if args.check:
            return 1

    if args.check:
        return _check_pending(pending)

    _write_pending(pending, output_root)
    return 0


def main() -> int:
    return run_app(app)


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())

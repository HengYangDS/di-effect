"""Sync tooling package lists in the root pyproject.toml (SSOT)."""

# ============================================================================
# Imports
# ============================================================================

import shlex
from pathlib import Path
from types import SimpleNamespace
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_stdlib.text.sections import require_section
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._pyproject_io import load_pyproject
from scripts._shared._script_utils import PACKAGES_DIRNAME
from scripts._shared._script_utils import iter_package_dirs as _iter_package_dirs
from scripts._shared._script_utils import package_module_name
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


SECTION_PYTEST = 'tool.pytest.ini_options'
SECTION_COVERAGE = 'tool.coverage.run'
SECTION_MYPY = 'tool.mypy'
SECTION_RUFF_ISORT = 'tool.ruff.lint.isort'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Sync tooling package lists in the root pyproject.toml.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    check: bool = typer.Option(False, '--check', help='Check without writing changes.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Sync tooling lists in the root pyproject.

    Args:
        ctx (typer.Context): Typer context.
        check (bool): Whether to only check for changes.
        config_path (Optional[str]): Optional config path override.
        config_section (Optional[str]): Optional config section override.
        log_json (bool): Whether to emit JSON logs.

    Returns:
        int: Exit code.
    """
    args = SimpleNamespace(check=check)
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


def _iter_packages(root: Path) -> Iterable[Tuple[str, str, str]]:
    """Yield package names, module names, and source paths.

    Args:
        root (Path): Repository root.

    Yields:
        Iterable[Tuple[str, str, str]]: (package, module, src_path) entries.
    """
    for entry in _iter_package_dirs(root):
        pyproject = entry / 'pyproject.toml'
        if not pyproject.exists():
            continue
        data = load_pyproject(pyproject)
        project = data.get('project')
        if not isinstance(project, dict):
            continue
        name = project.get('name')
        if not isinstance(name, str) or not name:
            continue
        module = package_module_name(name)
        src_path = (Path(PACKAGES_DIRNAME) / entry.name / 'src').as_posix()
        yield name, module, src_path


def _normalize_order(modules: List[str], preferred: Optional[List[str]]) -> List[str]:
    """Normalize module order, honoring preferred ordering.

    Args:
        modules (List[str]): Module names to order.
        preferred (Optional[List[str]]): Optional preferred ordering.

    Returns:
        List[str]: Ordered module names.
    """
    if preferred:
        ordered = [item for item in preferred if item in modules]
        remaining = sorted(item for item in modules if item not in ordered)
        return ordered + remaining
    return sorted(modules)


def _format_addopts(tokens: Sequence[str]) -> str:
    """Format pytest addopts tokens for multiline output.

    Args:
        tokens (Sequence[str]): Pytest addopts tokens.

    Returns:
        str: Multiline formatted addopts.
    """
    grouped: List[str] = []
    skip_next = False
    for idx, token in enumerate(tokens):
        if skip_next:
            skip_next = False
            continue
        if token in ('-m', '-n', '--maxprocesses', '--numprocesses') and idx + 1 < len(tokens):
            grouped.append(f'{token} {shlex.quote(tokens[idx + 1])}')
            skip_next = True
            continue
        grouped.append(shlex.quote(token))
    return '\n'.join(grouped)


def _build_addopts(existing: str, modules: Sequence[str]) -> str:
    """Build pytest addopts with coverage entries.

    Args:
        existing (str): Existing addopts string.
        modules (Sequence[str]): Module names to add.

    Returns:
        str: Updated addopts string.
    """
    tokens = shlex.split(existing)
    cleaned: List[str] = []
    skip_next = False
    for token in tokens:
        if skip_next:
            skip_next = False
            continue
        if token == '--cov':
            skip_next = True
            continue
        if token.startswith('--cov='):
            continue
        cleaned.append(token)

    insert_at = len(cleaned)
    for idx, token in enumerate(cleaned):
        if token == '--cov-branch' or token.startswith('--cov-report'):
            insert_at = idx
            break

    cov_tokens = [f'--cov={module}' for module in modules]
    new_tokens = cleaned[:insert_at] + cov_tokens + cleaned[insert_at:]
    return _format_addopts(new_tokens)


def _replace_list(
    lines: List[str],
    section: str,
    key: str,
    values: Sequence[str],
) -> None:
    """Replace a TOML list value inside a section.

    Args:
        lines (List[str]): TOML file lines.
        section (str): Section name.
        key (str): Key to replace.
        values (Sequence[str]): List values to set.

    Raises:
        ValueError: When the section or key cannot be resolved.
    """
    start, end = require_section(lines, section)
    key_line_idx = None
    for idx in range(start, end):
        if lines[idx].lstrip().startswith(f'{key} = ['):
            key_line_idx = idx
            break
    if key_line_idx is None:
        raise ValueError(f'Key {key!r} not found in section [{section}]')

    close_idx = None
    for idx in range(key_line_idx, end):
        if ']' in lines[idx]:
            close_idx = idx
            break
    if close_idx is None:
        raise ValueError(f'List for key {key!r} not closed in section [{section}]')

    indent = lines[key_line_idx].split(key, 1)[0]
    item_indent = indent + '  '
    new_block = [f'{indent}{key} = [']
    for value in values:
        new_block.append(f'{item_indent}"{value}",')
    new_block.append(f'{indent}]')
    lines[key_line_idx : close_idx + 1] = new_block


_TRIPLE_QUOTES = ('"""', "'''")
_MIN_QUOTE_COUNT = 2


def _detect_multiline_quote(line: str) -> Optional[str]:
    """Detect triple-quote delimiters in a line.

    Args:
        line (str): Line to inspect.

    Returns:
        Optional[str]: Quote delimiter when present.
    """
    for quote in _TRIPLE_QUOTES:
        if quote in line:
            return quote
    return None


def _find_multiline_end(lines: List[str], start: int, end: int, quote: str) -> int:
    """Find the end index for a multiline quoted scalar.

    Args:
        lines (List[str]): TOML file lines.
        start (int): Start line index.
        end (int): Section end index.
        quote (str): Quote delimiter.

    Returns:
        int: End line index for the multiline scalar.
    """
    if lines[start].count(quote) >= _MIN_QUOTE_COUNT:
        return start
    for idx in range(start + 1, end):
        if quote in lines[idx]:
            return idx
    return start


def _format_multiline_scalar_block(
    *,
    indent: str,
    key: str,
    parts: List[str],
    quote: str,
) -> List[str]:
    """Format a multiline scalar assignment block.

    Args:
        indent (str): Leading indentation.
        key (str): Scalar key name.
        parts (List[str]): Scalar content lines.
        quote (str): Quote delimiter.

    Returns:
        List[str]: Formatted scalar block lines.
    """
    if not parts:
        return [f'{indent}{key} = ""']
    if len(parts) == 1:
        return [f'{indent}{key} = {quote}{parts[0]}{quote}']
    block = [f'{indent}{key} = {quote}{parts[0]}']
    block.extend(parts[1:-1])
    block.append(f'{parts[-1]}{quote}')
    return block


def _replace_scalar(
    lines: List[str],
    section: str,
    key: str,
    value: str,
) -> None:
    """Replace a scalar value inside a TOML section.

    Args:
        lines (List[str]): TOML file lines.
        section (str): Section name.
        key (str): Key to replace.
        value (str): Scalar value to set.

    Raises:
        ValueError: When the section or key cannot be resolved.
    """
    start, end = require_section(lines, section)
    for idx in range(start, end):
        if lines[idx].lstrip().startswith(f'{key} ='):
            indent = lines[idx].split(key, 1)[0]
            if '\n' not in value:
                lines[idx] = f'{indent}{key} = "{value}"'
                return

            parts = value.splitlines()
            quote = _detect_multiline_quote(lines[idx]) or '"""'
            new_block = _format_multiline_scalar_block(
                indent=indent,
                key=key,
                parts=parts,
                quote=quote,
            )
            close_idx = _find_multiline_end(lines, idx, end, quote)
            lines[idx : close_idx + 1] = new_block
            return
    raise ValueError(f'Key {key!r} not found in section [{section}]')


def _run(args: SimpleNamespace) -> int:
    """Execute the tooling list sync.

    Args:
        args (SimpleNamespace): Parsed CLI args.

    Returns:
        int: Exit code.

    Raises:
        TypeError: When pytest addopts are not a string.
    """
    root = repo_root()
    pyproject_path = root / 'pyproject.toml'

    data = load_pyproject(pyproject_path)
    tool = data.get('tool', {})
    coverage_sources = (
        tool.get('coverage', {}).get('run', {}).get('source', []) if isinstance(tool, dict) else []
    )
    if not isinstance(coverage_sources, list):
        coverage_sources = []
    coverage_sources = [item for item in coverage_sources if isinstance(item, str)]

    packages = list(_iter_packages(root))
    modules = [module for _, module, _ in packages]
    module_to_path = {module: path for _, module, path in packages}
    ordered_modules = _normalize_order(modules, coverage_sources)
    ordered_paths = [
        module_to_path[module] for module in ordered_modules if module in module_to_path
    ]

    pytest_addopts = (
        tool.get('pytest', {}).get('ini_options', {}).get('addopts')
        if isinstance(tool, dict)
        else None
    )
    if not isinstance(pytest_addopts, str):
        raise TypeError('tool.pytest.ini_options.addopts must be a string')

    new_addopts = _build_addopts(pytest_addopts, ordered_modules)
    content = read_text(pyproject_path, encoding='utf-8')
    lines = content.splitlines()

    _replace_scalar(lines, SECTION_PYTEST, 'addopts', new_addopts)
    _replace_list(lines, SECTION_COVERAGE, 'source', ordered_modules)
    _replace_list(lines, SECTION_MYPY, 'files', ordered_paths)
    _replace_list(lines, SECTION_RUFF_ISORT, 'known-first-party', ordered_modules)

    updated = '\n'.join(lines)
    if content.endswith('\n'):
        updated += '\n'

    if updated == content:
        emit_line('Tooling lists already up to date.')
        return 0

    if args.check:
        emit_line('Tooling lists are out of date. Run scripts/sync/sync_tooling_lists.py')
        return 1

    write_text(pyproject_path, updated, encoding='utf-8', newline='\n')
    emit_line('Updated tooling lists in pyproject.toml.')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint.

    Returns:
        int: Exit code.
    """
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

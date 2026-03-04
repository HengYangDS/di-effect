"""Sync tooling package lists and Python targets in root pyproject.toml (SSOT)."""

# ============================================================================
# Imports
# ============================================================================

import re
import shlex
from pathlib import Path
from types import SimpleNamespace
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_stdlib.text.sections import require_section
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.packaging.pyproject_io import load_pyproject
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.layout import PACKAGES_DIRNAME
from di_effect_tooling.repo.packages import iter_package_dirs as _iter_package_dirs
from di_effect_tooling.repo.packages import package_module_name
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


SECTION_PYTEST = 'tool.pytest.ini_options'
SECTION_COVERAGE = 'tool.coverage.run'
SECTION_MYPY = 'tool.mypy'
SECTION_TY_ENV = 'tool.ty.environment'
SECTION_RUFF = 'tool.ruff'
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
    """Yield package names, module names, and source paths."""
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
    """Normalize module order, honoring preferred ordering."""
    if preferred:
        ordered = [item for item in preferred if item in modules]
        remaining = sorted(item for item in modules if item not in ordered)
        return ordered + remaining
    return sorted(modules)


def _format_addopts(tokens: Sequence[str]) -> str:
    """Format pytest addopts tokens for multiline output."""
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
    """Build pytest addopts with coverage entries."""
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
    """Detect triple-quote delimiters in a line."""
    for quote in _TRIPLE_QUOTES:
        if quote in line:
            return quote
    return None


def _find_multiline_end(lines: List[str], start: int, end: int, quote: str) -> int:
    """Find the end index for a multiline quoted scalar."""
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
    """Format a multiline scalar assignment block."""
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


def _parse_python_major_minor(value: str) -> Tuple[int, int]:
    """Parse major.minor components from a Python version string."""
    parts = [int(item) for item in re.findall(r'\d+', value)[:2]]
    if not parts:
        raise ValueError(f'Invalid Python version: {value!r}')
    if len(parts) == 1:
        parts.append(0)
    return parts[0], parts[1]


def _to_ruff_target(value: str) -> str:
    """Render Ruff target-version from a Python version string."""
    major, minor = _parse_python_major_minor(value)
    return f'py{major}{minor}'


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
    python_policy = tool.get('di_effect', {}).get('python') if isinstance(tool, dict) else None
    if not isinstance(python_policy, dict):
        raise TypeError('tool.di_effect.python section is missing or invalid')
    mypy_python = python_policy.get('mypy')
    ty_python = python_policy.get('ty')
    ruff_python = python_policy.get('ruff')
    if not isinstance(mypy_python, str) or not mypy_python:
        raise TypeError('tool.di_effect.python.mypy must be a non-empty string')
    if not isinstance(ty_python, str) or not ty_python:
        raise TypeError('tool.di_effect.python.ty must be a non-empty string')
    if not isinstance(ruff_python, str) or not ruff_python:
        raise TypeError('tool.di_effect.python.ruff must be a non-empty string')

    new_addopts = _build_addopts(pytest_addopts, ordered_modules)
    content = read_text(pyproject_path, encoding='utf-8')
    lines = content.splitlines()

    _replace_scalar(lines, SECTION_PYTEST, 'addopts', new_addopts)
    _replace_scalar(lines, SECTION_MYPY, 'python_version', mypy_python)
    _replace_scalar(lines, SECTION_TY_ENV, 'python-version', ty_python)
    _replace_scalar(lines, SECTION_RUFF, 'target-version', _to_ruff_target(ruff_python))
    _replace_list(lines, SECTION_COVERAGE, 'source', ordered_modules)
    _replace_list(lines, SECTION_MYPY, 'files', ordered_paths)
    _replace_list(lines, SECTION_TY_ENV, 'extra-paths', [f'./{path}' for path in ordered_paths])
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

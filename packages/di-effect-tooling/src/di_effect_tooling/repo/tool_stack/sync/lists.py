"""Sync tooling package lists and Python targets in root pyproject.toml.

Responsibility: align tracked tooling/package lists and Python target versions in repo SSOT.
Usage: invoke via `di-effect repo tool-stack sync-lists`.
Boundary: mutates root `pyproject.toml` only; package discovery and policy loading stay package-owned.
"""

# ============================================================================
# Imports
# ============================================================================

import shlex
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.config.loaders.formats.toml import write_toml_text
from di_effect_stdlib.io.text import read_text_lines
from di_effect_stdlib.text import require_section
from di_effect_tooling.cli.metadata.package import collect_package_records_or_raise
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import build_check_command
from di_effect_tooling.cli.runtime_support.config import prepare_cli_args  # noqa: F401
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.python.policy import load_python_config
from di_effect_tooling.python.policy import parse_python_major_minor
from di_effect_tooling.python.policy import require_python_config_value
from di_effect_tooling.repo.policy.checks.quality.testing import load_testing_policy
from di_effect_tooling.repo.runtime.arguments.access import namespace_bool
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

SECTION_PYTEST = 'tool.pytest.ini_options'
SECTION_COVERAGE = 'tool.coverage.run'
SECTION_MYPY = 'tool.mypy'
SECTION_TY_ENV = 'tool.ty.environment'
SECTION_RUFF = 'tool.ruff'
SECTION_RUFF_ISORT = 'tool.ruff.lint.isort'

# ============================================================================
# Private Helpers
# ============================================================================


def _iter_packages(root: Path) -> Iterable[Tuple[str, str, str]]:
    for package in collect_package_records_or_raise(root=root):
        yield (
            package.name,
            package.module_name,
            package.src_path.relative_to(root).as_posix(),
        )


def _normalize_order(modules: List[str], preferred: Optional[List[str]]) -> List[str]:
    if preferred:
        ordered = [item for item in preferred if item in modules]
        remaining = sorted(item for item in modules if item not in ordered)
        return ordered + remaining
    return sorted(modules)


def _mypy_files(packages: Sequence[Tuple[str, str, str]], root: Path) -> List[str]:
    """Return package src roots that actually contain Python sources."""
    files: List[str] = []
    seen = set()
    for _, _, src_rel in packages:
        src_path = root / src_rel
        if not src_path.is_dir():
            continue
        if not any(iter_repo_paths_by_suffix(src_path, suffixes=['.py', '.pyi'])):
            continue
        if src_rel in seen:
            continue
        seen.add(src_rel)
        files.append(src_rel)
    return sorted(files)


def _format_addopts(tokens: Sequence[str]) -> str:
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
    tokens = shlex.split(existing)
    cleaned: List[str] = []
    skip_next = False
    for arg_token in tokens:
        if skip_next:
            skip_next = False
            continue
        if arg_token == '--cov':  # noqa: S105 - coverage CLI flag
            skip_next = True
            continue
        if arg_token.startswith('--cov='):
            continue
        cleaned.append(arg_token)

    insert_at = len(cleaned)
    for idx, arg_token in enumerate(cleaned):
        if (
            arg_token == '--cov-branch'  # noqa: S105 - coverage CLI flag
            or arg_token.startswith('--cov-report')
        ):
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


def _detect_multiline_quote(line: str) -> Optional[str]:
    for quote in _TRIPLE_QUOTES:
        if quote in line:
            return quote
    return None


def _find_multiline_end(lines: List[str], start: int, end: int, quote: str) -> int:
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


def _to_ruff_target(value: str) -> str:
    major, minor = parse_python_major_minor(value, label='tool.di_effect.python.ruff')
    return f'py{major}{minor}'


def _run(args: object) -> int:
    root = repo_root()
    pyproject_path = root / 'pyproject.toml'
    testing_policy = load_testing_policy(root)
    coverage_sources = list(testing_policy.coverage_sources)

    packages = list(_iter_packages(root))
    modules = [module for _, module, _ in packages]
    mypy_files = _mypy_files(packages, root)
    ordered_modules = _normalize_order(modules, coverage_sources)

    pytest_addopts = testing_policy.pytest_addopts
    if not isinstance(pytest_addopts, str):
        raise TypeError('tool.pytest.ini_options.addopts must be a string')
    python_policy = load_python_config(root)
    mypy_python = require_python_config_value(python_policy, key='mypy')
    ty_python = require_python_config_value(python_policy, key='ty')
    ruff_python = require_python_config_value(python_policy, key='ruff')

    new_addopts = _build_addopts(pytest_addopts, ordered_modules)
    content, lines = read_text_lines(pyproject_path, encoding='utf-8')

    _replace_scalar(lines, SECTION_PYTEST, 'addopts', new_addopts)
    _replace_scalar(lines, SECTION_MYPY, 'python_version', mypy_python)
    _replace_scalar(lines, SECTION_TY_ENV, 'python-version', ty_python)
    _replace_scalar(lines, SECTION_RUFF, 'target-version', _to_ruff_target(ruff_python))
    _replace_list(lines, SECTION_COVERAGE, 'source', ordered_modules)
    _replace_list(lines, SECTION_MYPY, 'files', mypy_files)
    _replace_list(lines, SECTION_RUFF_ISORT, 'known-first-party', ordered_modules)

    updated = '\n'.join(lines)
    if content.endswith('\n'):
        updated += '\n'

    if updated == content:
        emit_line('Tooling lists already up to date.')
        return 0

    if namespace_bool(args, 'check'):
        emit_line('Tooling lists are out of date. Run di-effect repo tool-stack sync-lists')
        return 1

    write_toml_text(pyproject_path, updated, encoding='utf-8', newline='\n')
    emit_line('Updated tooling lists in pyproject.toml.')
    return 0


# ============================================================================
# Module State
# ============================================================================

_TRIPLE_QUOTES = ('"""', "'''")
_MIN_QUOTE_COUNT = 2
app, run = build_check_command(
    app_help='Sync tooling package lists in the root pyproject.toml.',
    runner=_run,
)

# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)

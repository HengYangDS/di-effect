"""Sync tooling package lists in the root pyproject.toml (SSOT)."""

# ============================================================================
# Imports
# ============================================================================

import shlex
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._script_utils import repo_root
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

app = typer.Typer(
    help='Sync tooling package lists in the root pyproject.toml.',
    add_completion=False,
)

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)


try:
    import tomllib
except ImportError:  # pragma: no cover - Python < 3.11
    try:
        import tomli as tomllib  # type: ignore
    except ImportError as exc:  # pragma: no cover
        raise SystemExit('tomllib or tomli is required to parse pyproject.toml') from exc


SECTION_PYTEST = 'tool.pytest.ini_options'
SECTION_COVERAGE = 'tool.coverage.run'
SECTION_MYPY = 'tool.mypy'
SECTION_RUFF_ISORT = 'tool.ruff.lint.isort'

# ============================================================================
# Helpers
# ============================================================================


@app.command()
def run(
    ctx: typer.Context,
    check: bool = typer.Option(False, '--check', help='Check without writing changes.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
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


def load_pyproject(path: Path) -> Dict[str, object]:
    content = path.read_text(encoding='utf-8-sig')
    return tomllib.loads(content)


def read_text(path: Path) -> str:
    return path.read_text(encoding='utf-8')


def write_text_utf8_lf(path: Path, content: str) -> None:
    with path.open('w', encoding='utf-8', newline='\n') as handle:
        handle.write(content)


def iter_packages(root: Path) -> Iterable[Tuple[str, str, str]]:
    packages_dir = root / 'packages'
    for entry in sorted(packages_dir.iterdir()):
        if not entry.is_dir():
            continue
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
        module = name.replace('-', '_')
        src_path = (Path('packages') / entry.name / 'src').as_posix()
        yield name, module, src_path


def normalize_order(modules: List[str], preferred: Optional[List[str]]) -> List[str]:
    if preferred:
        ordered = [item for item in preferred if item in modules]
        remaining = sorted(item for item in modules if item not in ordered)
        return ordered + remaining
    return sorted(modules)


def build_addopts(existing: str, modules: Sequence[str]) -> str:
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
    return ' '.join(new_tokens)


def find_section(lines: List[str], section: str) -> Tuple[int, int]:
    start = None
    for idx, line in enumerate(lines):
        if line.strip() == f'[{section}]':
            start = idx
            break
    if start is None:
        raise ValueError(f'Section [{section}] not found')
    end = len(lines)
    for idx in range(start + 1, len(lines)):
        if lines[idx].startswith('['):
            end = idx
            break
    return start, end


def replace_list(
    lines: List[str],
    section: str,
    key: str,
    values: Sequence[str],
) -> None:
    start, end = find_section(lines, section)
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


def replace_scalar(
    lines: List[str],
    section: str,
    key: str,
    value: str,
) -> None:
    start, end = find_section(lines, section)
    for idx in range(start, end):
        if lines[idx].lstrip().startswith(f'{key} ='):
            indent = lines[idx].split(key, 1)[0]
            lines[idx] = f'{indent}{key} = "{value}"'
            return
    raise ValueError(f'Key {key!r} not found in section [{section}]')


def _run(args) -> int:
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

    packages = list(iter_packages(root))
    modules = [module for _, module, _ in packages]
    module_to_path = {module: path for _, module, path in packages}
    ordered_modules = normalize_order(modules, coverage_sources)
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

    new_addopts = build_addopts(pytest_addopts, ordered_modules)
    content = read_text(pyproject_path)
    lines = content.splitlines()

    replace_scalar(lines, SECTION_PYTEST, 'addopts', new_addopts)
    replace_list(lines, SECTION_COVERAGE, 'source', ordered_modules)
    replace_list(lines, SECTION_MYPY, 'files', ordered_paths)
    replace_list(lines, SECTION_RUFF_ISORT, 'known-first-party', ordered_modules)

    updated = '\n'.join(lines)
    if content.endswith('\n'):
        updated += '\n'

    if updated == content:
        print('Tooling lists already up to date.')
        return 0

    if args.check:
        print('Tooling lists are out of date. Run scripts/sync/sync_tooling_lists.py')
        return 1

    write_text_utf8_lf(pyproject_path, updated)
    print('Updated tooling lists in pyproject.toml.')
    return 0


def main() -> int:
    return run_app(app)


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())

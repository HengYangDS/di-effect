"""Validate doc commands that invoke local modules."""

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

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.lint.gate_policy import DOC_MODULES_DEFAULT_PATHS
from di_effect_tooling.lint.gate_policy import DOC_MODULES_LOCAL_PREFIXES
from di_effect_tooling.lint.gate_policy import DOC_MODULES_PLACEHOLDER_MARKERS
from di_effect_tooling.lint.gate_policy import DOC_MODULES_PLACEHOLDER_TOKENS
from di_effect_tooling.lint.gate_policy import DOC_MODULES_TOKEN_WRAPPERS
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

LOCAL_PREFIXES = DOC_MODULES_LOCAL_PREFIXES
PLACEHOLDER_MARKERS = DOC_MODULES_PLACEHOLDER_MARKERS
PLACEHOLDER_TOKENS = DOC_MODULES_PLACEHOLDER_TOKENS
MODULE_TOKEN_WRAPPERS = DOC_MODULES_TOKEN_WRAPPERS

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Validate python -m commands that reference local modules.',
    add_completion=False,
)

_PATHS_ARG = typer.Argument(
    None,
    help='Markdown files or directories to scan (defaults to docs/examples/README).',
)


@app.command()
def run(
    ctx: typer.Context,
    paths: Optional[List[str]] = _PATHS_ARG,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Validate local module references in doc commands.

    Args:
        ctx: Typer context.
        paths: Optional markdown file or directory paths to scan.
        config_path: Optional configuration file path.
        config_section: Optional configuration section name.
        log_json: When True, emit log output as JSON.

    Returns:
        Process exit code, where 0 is success.
    """
    args = SimpleNamespace(paths=paths)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = repo_root()
    raw_paths = [Path(item) for item in (args.paths or [])]
    md_paths = resolve_doc_paths(
        root,
        paths=raw_paths or _default_paths(root),
        repo_root=root,
    )
    if not md_paths:
        emit_check_skip('Doc module commands', reason='no markdown files to check')
        return 0
    missing = _check_modules(md_paths, root)
    if not missing:
        emit_check_success('Doc module commands')
        return 0
    emit_check_failure_report(
        'Doc module commands',
        issues=_format_missing(missing, root),
        hint='update python -m examples to reference existing local modules or mark placeholders explicitly',
    )
    return 1


# ============================================================================
# Helpers
# ============================================================================


def _default_paths(root: Path) -> List[Path]:
    """Return the default doc paths to scan."""
    return [root / rel_path for rel_path in DOC_MODULES_DEFAULT_PATHS]


def _should_check(module: str) -> bool:
    """Return True when the module should be validated."""
    if not module.startswith(LOCAL_PREFIXES):
        return False
    if module.endswith('.'):
        return False
    if any(marker in module for marker in PLACEHOLDER_MARKERS):
        return False
    return not any(token in module for token in PLACEHOLDER_TOKENS)


def _module_exists(root: Path, module: str) -> bool:
    """Return True when the module resolves to a file or package."""
    rel_path = Path(*module.split('.'))
    return (root / f'{rel_path}.py').exists() or (root / rel_path / '__main__.py').exists()


def _normalize_module_token(token: str) -> str:
    """Strip markdown/table wrappers around a module token."""
    return token.strip().strip(MODULE_TOKEN_WRAPPERS)


def _extract_modules(lines: Iterable[str]) -> List[Tuple[str, int, str]]:
    """Extract local module references from python -m lines."""
    matches: List[Tuple[str, int, str]] = []
    for idx, line in enumerate(lines, 1):
        if 'python' not in line or '-m' not in line:
            continue
        try:
            tokens = shlex.split(line, posix=True)
        except ValueError:
            continue
        for pos, token in enumerate(tokens):
            if token != '-m' or pos + 1 >= len(tokens):
                continue
            if not any(item.startswith('python') for item in tokens[:pos]):
                continue
            module = _normalize_module_token(tokens[pos + 1])
            if not module:
                continue
            matches.append((module, idx, line.rstrip()))
    return matches


def _check_modules(md_paths: Sequence[Path], root: Path) -> List[Tuple[str, Path, int, str]]:
    """Validate module references across markdown files."""
    missing: List[Tuple[str, Path, int, str]] = []
    for md_path in md_paths:
        text = read_text(md_path, errors='ignore')
        for module, line_no, line in _extract_modules(text.splitlines()):
            if not _should_check(module):
                continue
            if not _module_exists(root, module):
                missing.append((module, md_path, line_no, line))
    return missing


def _format_missing(entries: Sequence[Tuple[str, Path, int, str]], root: Path) -> List[str]:
    """Format missing module references for output."""
    lines: List[str] = []
    for module, path, line_no, line in entries:
        rel = path.relative_to(root).as_posix()
        lines.append('{0} ({1}:{2}) -> {3}'.format(module, rel, line_no, line.strip()))
    return lines


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the CLI entry point."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

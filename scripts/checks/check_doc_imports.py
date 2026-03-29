"""Validate Markdown import examples against repository-owned Python surfaces."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from types import SimpleNamespace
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
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.import_surface_analysis import resolve_module_file
from di_effect_tooling.repo.import_surface_analysis import symbol_exists
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

SUPPORTED_FENCE_LANGUAGES = frozenset(('python', 'pycon'))
ALLOW_CONTEXT_TOKENS = (
    'wrong',
    'incorrect',
    'invalid',
    'missing',
    'legacy',
    'deprecated',
    'do not use',
    '# before',
    '# old',
)
IMPORT_RE = re.compile(r'^\s*(?:>>> ?)?from\s+(di_effect_[A-Za-z0-9_.]+)\s+import\s+(.+)$')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Validate Markdown imports against real repository modules and symbols.',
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
    """Validate doc import examples.

    Args:
        ctx: Typer context.
        paths: Optional markdown files or directories to scan.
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
        emit_check_skip('Doc import examples', reason='no markdown files to check')
        return 0
    issues = _collect_issues(root, md_paths)
    if not issues:
        emit_check_success('Doc import examples')
        return 0
    emit_check_failure_report(
        'Doc import examples',
        issues=issues,
        hint='use real owning modules and symbols; do not document alias or non-existent imports',
    )
    return 1


# ============================================================================
# Helpers
# ============================================================================


def _default_paths(root: Path) -> List[Path]:
    """Return the default doc paths to scan."""
    return [root / rel_path for rel_path in DOC_MODULES_DEFAULT_PATHS]


def _collect_issues(root: Path, md_paths: Sequence[Path]) -> List[str]:
    """Collect doc import issues across markdown files."""
    issues: List[str] = []
    for md_path in md_paths:
        rel = md_path.relative_to(root).as_posix()
        text = read_text(md_path, encoding='utf-8-sig', errors='replace')
        issues.extend(_scan_markdown(rel, text, root))
    return issues


def _scan_markdown(rel_path: str, text: str, root: Optional[Path] = None) -> List[str]:
    """Return import issues from supported markdown code fences."""
    resolved_root = root or repo_root()
    issues: List[str] = []
    in_fence = False
    active_language = ''
    block: List[Tuple[int, str]] = []
    for line_no, line in enumerate(text.splitlines(), 1):
        if line.startswith('```'):
            if in_fence and active_language in SUPPORTED_FENCE_LANGUAGES:
                issues.extend(_scan_numbered_lines(rel_path, block, resolved_root))
            if in_fence:
                in_fence = False
                active_language = ''
                block = []
                continue
            in_fence = True
            active_language = line[3:].strip().lower()
            block = []
            continue
        if in_fence and active_language in SUPPORTED_FENCE_LANGUAGES:
            block.append((line_no, line))
    if in_fence and active_language in SUPPORTED_FENCE_LANGUAGES and block:
        issues.extend(_scan_numbered_lines(rel_path, block, resolved_root))
    return issues


def _scan_numbered_lines(
    rel_path: str,
    numbered_lines: Sequence[Tuple[int, str]],
    root: Path,
) -> List[str]:
    """Return import issues from one numbered line sequence."""
    issues: List[str] = []
    previous_line = ''
    for line_no, raw_line in numbered_lines:
        line = str(raw_line or '')
        lower = line.lower()
        match = IMPORT_RE.match(line)
        comment_fragment = _comment_fragment(lower)
        if match is None or _allows_context(comment_fragment, previous_line):
            previous_line = lower.strip() if line.strip() else ''
            continue
        module = str(match.group(1)).strip()
        module_file = resolve_module_file(root, module)
        if module_file is None:
            issues.append(
                '{0}:{1}: import module `{2}` does not exist in repository sources'.format(
                    rel_path,
                    line_no,
                    module,
                )
            )
            previous_line = lower.strip() if line.strip() else ''
            continue
        for symbol in _split_imported_symbols(str(match.group(2) or '')):
            if symbol_exists(module_file, symbol):
                continue
            issues.append(
                (
                    '{0}:{1}: import target `from {2} import {3}` does not exist in '
                    'repository sources'
                ).format(rel_path, line_no, module, symbol)
            )
        previous_line = lower.strip() if line.strip() else ''
    return issues


def _allows_context(comment_fragment: str, previous_line: str) -> bool:
    """Return whether surrounding text marks one import as intentionally invalid."""
    haystack = '\n'.join(part for part in (previous_line, comment_fragment) if part)
    return any(token in haystack for token in ALLOW_CONTEXT_TOKENS)


def _comment_fragment(line: str) -> str:
    """Return the inline comment fragment for one line, normalized for matching."""
    parts = line.split('#', 1)
    if len(parts) < 2:
        return ''
    return '# {0}'.format(parts[1].strip())


def _split_imported_symbols(raw: str) -> Tuple[str, ...]:
    """Return normalized imported symbol names from one import tail."""
    commentless = raw.split('#', 1)[0].replace('(', ' ').replace(')', ' ').strip()
    if not commentless:
        return ()
    symbols = []
    for chunk in commentless.split(','):
        token = chunk.strip()
        if not token:
            continue
        base = token.split(' as ', 1)[0].strip()
        if base:
            symbols.append(base)
    return tuple(symbols)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the CLI entry point."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

#!/usr/bin/env python3
"""Fail if Sphinx/MyST-only syntax appears in Markdown."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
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
from di_effect_tooling.repo.doc_native_markdown_policy import DOC_NATIVE_MARKDOWN_FENCE_RE
from di_effect_tooling.repo.doc_native_markdown_policy import DOC_NATIVE_MARKDOWN_MYST_DIRECTIVE_RE
from di_effect_tooling.repo.doc_native_markdown_policy import DOC_NATIVE_MARKDOWN_MYST_FENCE_RE
from di_effect_tooling.repo.doc_native_markdown_policy import DOC_NATIVE_MARKDOWN_MYST_ROLE_RE
from di_effect_tooling.repo.doc_native_markdown_policy import DOC_NATIVE_MARKDOWN_ROLE_RE
from di_effect_tooling.repo.doc_native_markdown_policy import DOC_NATIVE_MARKDOWN_RST_DIRECTIVE_RE
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

FENCE_RE = DOC_NATIVE_MARKDOWN_FENCE_RE
MYST_FENCE_RE = DOC_NATIVE_MARKDOWN_MYST_FENCE_RE
RST_DIRECTIVE_RE = DOC_NATIVE_MARKDOWN_RST_DIRECTIVE_RE
MYST_DIRECTIVE_RE = DOC_NATIVE_MARKDOWN_MYST_DIRECTIVE_RE
ROLE_RE = DOC_NATIVE_MARKDOWN_ROLE_RE
MYST_ROLE_RE = DOC_NATIVE_MARKDOWN_MYST_ROLE_RE

# ============================================================================
# CLI
# ============================================================================

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Markdown files or directories to scan (defaults to docs/ and rules/).',
)

app = typer.Typer(
    help='Fail if Sphinx/MyST-only syntax appears in Markdown.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    paths: List[Path] = PATHS_ARGUMENT,
    *,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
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
    candidates = resolve_doc_paths(root, paths=args.paths, repo_root=root)
    if not candidates:
        emit_check_skip('Native Markdown syntax', reason='no markdown files to check')
        return 0

    offenders: List[str] = []
    for path in candidates:
        rel_path = path.relative_to(root)
        text = read_text(path, encoding='utf-8-sig', errors='replace')
        offenders.extend(_scan_lines(text.splitlines(), rel_path.as_posix()))

    if offenders:
        emit_check_failure_report(
            'Native Markdown syntax',
            issues=offenders,
            hint='remove Sphinx/MyST directives or move them to .rst files',
        )
        return 1

    emit_check_success('Native Markdown syntax')
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _scan_lines(lines: List[str], rel_path: str) -> List[str]:
    """Scan lines."""
    offenders: List[str] = []
    fence = None
    fence_len = 0
    for line_no, line in enumerate(lines, 1):
        stripped = line.rstrip('\n')
        fence, fence_len, is_fence = _update_fence_state(stripped, fence, fence_len)
        if is_fence:
            if MYST_FENCE_RE.match(stripped):
                offenders.append(f'{rel_path}:{line_no} uses MyST fence directive')
            continue
        if fence is not None:
            continue
        offenders.extend(_check_line(stripped, rel_path, line_no))
    return offenders


def _update_fence_state(
    line: str,
    fence: Optional[str],
    fence_len: int,
) -> Tuple[Optional[str], int, bool]:
    """Update fence state."""
    match = FENCE_RE.match(line)
    if not match:
        return fence, fence_len, False
    fence_chars = match.group(1)
    if fence is None:
        return fence_chars[0], len(fence_chars), True
    if fence_chars[0] == fence and len(fence_chars) >= fence_len:
        return None, 0, True
    return fence, fence_len, True


def _check_line(line: str, rel_path: str, line_no: int) -> List[str]:
    """Check line."""
    offenders: List[str] = []
    stripped = line.strip()
    if not stripped:
        return offenders
    if RST_DIRECTIVE_RE.match(stripped):
        offenders.append(f'{rel_path}:{line_no} uses reStructuredText directive')
    if MYST_DIRECTIVE_RE.match(stripped):
        offenders.append(f'{rel_path}:{line_no} uses MyST directive')
    cleaned = _strip_inline_code(line)
    if ROLE_RE.search(cleaned):
        offenders.append(f'{rel_path}:{line_no} uses Sphinx role')
    if MYST_ROLE_RE.search(cleaned):
        offenders.append(f'{rel_path}:{line_no} uses MyST role')
    return offenders


def _strip_inline_code(line: str) -> str:
    """Strip inline code."""
    result = []
    idx = 0
    inline_fence = None
    length = len(line)
    while idx < length:
        if line[idx] == '`':
            fence_len = 1
            while idx + fence_len < length and line[idx + fence_len] == '`':
                fence_len += 1
            if inline_fence is None:
                inline_fence = fence_len
            elif fence_len == inline_fence:
                inline_fence = None
            idx += fence_len
            continue
        if inline_fence is None:
            result.append(line[idx])
        idx += 1
    return ''.join(result)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

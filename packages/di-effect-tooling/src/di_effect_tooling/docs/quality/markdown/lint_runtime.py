"""Markdown lint command construction runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_tooling.docs.quality.scan_runtime import expand_markdown_path_selectors
from di_effect_tooling.lint.paths.markdown import MARKDOWNLINT_CONFIG
from di_effect_tooling.process.commands.discovery import resolve_npx_command
from di_effect_tooling.repo.policy.checks.quality.markdown_lint import MARKDOWN_LINT_NPX_PACKAGE
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_CONFIG = MARKDOWNLINT_CONFIG
MARKDOWNLINT_EXECUTABLE = 'markdownlint-cli2'

# ============================================================================
# Public API
# ============================================================================


def build_markdownlint_command(
    rel_paths: Sequence[str],
    *,
    config: Optional[str] = None,
    cache: bool = True,
    no_globs: bool = True,
) -> List[str]:
    """Build a markdownlint-cli2 command for one scoped Markdown path set."""
    command = [
        *_resolve_markdownlint_command(),
        '--config',
        str(config or DEFAULT_CONFIG),
    ]
    if cache:
        command.append('--cache')
    if no_globs and rel_paths:
        command.append('--no-globs')
        command.extend(':' + str(path) for path in rel_paths)
        return command
    command.extend(str(path) for path in rel_paths)
    return command


def normalize_markdownlint_literal_paths(paths: Sequence[Path], root: Path) -> List[str]:
    """Return markdownlint literal-path arguments for concrete files."""
    literals: List[str] = []
    for path in expand_markdown_path_selectors(
        paths,
        root=root,
        path_glob_matcher=matches_any_path_glob,
    ):
        normalized = path if path.is_absolute() else root / path
        literals.append(':' + normalized.relative_to(root).as_posix())
    return literals


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_markdownlint_command() -> List[str]:
    """Resolve markdownlint through local executable or tracked npx package fallback."""
    resolved = resolve_npx_command(
        MARKDOWN_LINT_NPX_PACKAGE,
        exec_name=MARKDOWNLINT_EXECUTABLE,
        install_hint=(
            'Install markdownlint-cli2 globally or ensure Node.js/npm is available so '
            '`npx --yes markdownlint-cli2@...` can run.'
        ),
        required=True,
    )
    return list(resolved)

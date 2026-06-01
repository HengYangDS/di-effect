"""Noncanonical artifact-path CLI.

Responsibility: fail when repository docs mention noncanonical artifact paths.
Usage: invoke via `di-effect repo check artifacts noncanonical`.
Boundary: doc scanning and cache handling only; marker policy stays in package helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Annotated

from di_effect_core.runtime.fingerprints.content import fingerprint_tokens
from di_effect_core.runtime.fingerprints.filesystem_content import append_path_content_tokens
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_issue_check
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.docs.runtime.paths import resolve_doc_paths
from di_effect_tooling.repo.artifact_defaults import E2E_ARTIFACTS_ROOT
from di_effect_tooling.repo.policy.checks.artifacts.noncanonical_artifact_paths import (
    NONCANONICAL_ARTIFACT_PATHS_CACHE_ENV,
)
from di_effect_tooling.repo.policy.checks.artifacts.noncanonical_artifact_paths import (
    NONCANONICAL_ARTIFACT_PATHS_CACHE_PATH_ENV,
)
from di_effect_tooling.repo.policy.checks.artifacts.noncanonical_artifact_paths import (
    NONCANONICAL_ARTIFACT_PATHS_CACHE_VERSION,
)
from di_effect_tooling.repo.policy.checks.artifacts.noncanonical_artifact_paths import (
    NONCANONICAL_ARTIFACT_PATHS_DEFAULT_CACHE_PATH,
)
from di_effect_tooling.repo.policy.checks.artifacts.noncanonical_artifact_paths import (
    NONCANONICAL_ARTIFACT_PATHS_MARKERS,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

NONCANONICAL_MARKERS = tuple(NONCANONICAL_ARTIFACT_PATHS_MARKERS)
CACHE_ENV = NONCANONICAL_ARTIFACT_PATHS_CACHE_ENV
CACHE_PATH_ENV = NONCANONICAL_ARTIFACT_PATHS_CACHE_PATH_ENV
CACHE_VERSION = NONCANONICAL_ARTIFACT_PATHS_CACHE_VERSION
DEFAULT_CACHE_PATH = Path(NONCANONICAL_ARTIFACT_PATHS_DEFAULT_CACHE_PATH)
_CACHE_KEY = 'artifact_path_markers'
PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.artifacts.noncanonical')
_EXPLICIT_OPTIONS: dict[str, tuple[str, ...]] = {}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Fail when repository docs mention noncanonical artifact paths.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run(
    *,
    config_path: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config',
            help='Config file path (prefer TOML; JSON only for tool-native machine mappings).',
            show_default=False,
        ),
    ] = None,
    config_section: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config-section',
            help='Config section path (TOML tables; JSON key path only for compatibility).',
            show_default=False,
        ),
    ] = None,
    log_json: Annotated[
        bool,
        cyclopts.Parameter(
            name='--log-json',
            negative=False,
            help='Emit JSON logs.',
            show_default=False,
        ),
    ] = False,
) -> int:
    """Run the non-canonical artifact path check."""
    args = prepare_cyclopts_callback_args(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
    )
    return _run_noncanonical_artifact_path_check(args)


# ============================================================================
# Private Helpers
# ============================================================================


def _run_noncanonical_artifact_path_check(_args: object) -> int:
    root = repo_root()
    docs_root = root / 'docs'
    if not docs_root.exists():
        emit_check_skip('Non-canonical artifact paths', reason='docs/ directory not found')
        return 0
    return run_fingerprint_issue_check(
        title='Non-canonical artifact paths',
        root=root,
        cache_env=CACHE_ENV,
        cache_path_env=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
        cache_version=CACHE_VERSION,
        cache_key=_CACHE_KEY,
        fingerprint_provider=lambda: _compute_fingerprint(root, docs_root),
        collect_issues=lambda: _collect_offenders(root, docs_root),
        hint=f'use var/evidence and {E2E_ARTIFACTS_ROOT}/* instead',
    )


def _compute_fingerprint(root: Path, docs_root: Path) -> str | None:
    tokens = [f'version:{CACHE_VERSION}']
    if not append_path_content_tokens(tokens, [Path(__file__).resolve()], root=root):
        return None
    doc_paths = resolve_doc_paths(docs_root, repo_root=root)
    if doc_paths and not append_path_content_tokens(tokens, sorted(doc_paths), root=root):
        return None
    if not doc_paths:
        tokens.append('docs:none')
    return fingerprint_tokens(tokens)


def _collect_offenders(root: Path, docs_root: Path) -> list[str]:
    offenders: list[str] = []
    for path in resolve_doc_paths(docs_root, repo_root=root):
        try:
            lines = read_lines(path, encoding='utf-8')
        except OSError:
            continue
        for idx, line in enumerate(lines, 1):
            for marker in NONCANONICAL_MARKERS:
                if marker in line:
                    rel = path.relative_to(root).as_posix()
                    offenders.append(f"{rel}:{idx} contains non-canonical path '{marker}'")
                    break
    return offenders


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)

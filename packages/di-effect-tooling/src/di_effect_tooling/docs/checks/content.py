"""Content-surface planning helpers for documentation checks.

Responsibility: build markdown, link, Mermaid, and prose check command rows.
Usage: imported from ``di_effect_tooling.docs.checks.planning`` and focused package tests.
Boundary: in-memory command planning only; probes local tool availability but does not execute tools.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

import di_effect_tooling.lint.vale_runtime as vale_runtime
from di_effect_tooling.docs.quality.markdown.lint_runtime import build_markdownlint_command
from di_effect_tooling.docs.runtime.paths import DOCS_DIRNAME
from di_effect_tooling.lint.gate_policy import DOC_CHECKS_CODESPELL_SCOPE
from di_effect_tooling.lint.gate_policy import DOC_CHECKS_LYCHEE_SCOPE
from di_effect_tooling.lint.paths.prose import CODESPELL_CONFIG
from di_effect_tooling.process.commands.argv import build_module_command
from di_effect_tooling.process.commands.discovery import find_executable
from di_effect_tooling.process.commands.discovery import require_executable
from di_effect_tooling.repo.paths.strings import normalize_repo_path
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import (
    build_docs_content_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import (
    build_docs_governance_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import (
    build_docs_quality_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import build_docs_tool_command

from ._catalog import _CONTENT_DOC_IMPORTS
from ._catalog import _CONTENT_DOC_MODULES
from ._catalog import _CONTENT_MARKDOWN_LINE_BREAKS
from ._catalog import _CONTENT_MARKDOWN_MATH_FORMULAS
from ._catalog import _CONTENT_MARKDOWN_STRUCTURE
from ._catalog import _CONTENT_NATIVE_MARKDOWN
from ._catalog import _DOC_AUTO_BLOCKS
from ._catalog import _DOC_COMPACT_METRICS
from ._catalog import _DOC_PATH_GUIDANCE
from ._catalog import _DOC_REFERENCE_BREAKS
from ._catalog import _LYCHEE_CONFIG
from ._catalog import _LYCHEE_EXCLUDED_PATH_PARTS
from ._catalog import _MARKDOWN_EOF
from ._catalog import _MARKDOWN_FILENAME_CASING
from ._catalog import _MARKDOWN_FORMAT_RUN
from ._catalog import _OPAQUE_STAGE_MARKERS
from ._catalog import _QUALITY_DOC_FRESHNESS
from ._catalog import _QUALITY_MARKDOWN_FORMAT
from ._catalog import _QUALITY_MARKDOWN_FORMAT_IDEMPOTENCE
from ._catalog import _VALE_RUN
from ._catalog import OptionalBool
from ._catalog import OptionalInt
from ._catalog import OptionalStr
from ._catalog import ScopeCommandBuilder
from ._catalog import Step
from .scope import build_chunked_steps
from .scope import build_steps_for_scope
from .scope import make_step

# ============================================================================
# Public API
# ============================================================================


def build_markdown_steps(rel_all: Sequence[str]) -> List[Step]:
    """Build Markdown-related check steps."""
    scope = list(rel_all) if rel_all else []
    steps = build_steps_for_scope(scope, _markdown_scope_builders())
    steps.extend(
        [
            make_step(
                'Check doc auto blocks', build_docs_tool_command(_DOC_AUTO_BLOCKS, '--check')
            ),
            make_step(
                'Check reference breaks',
                build_docs_tool_command(_DOC_REFERENCE_BREAKS, '--check'),
            ),
        ]
    )
    steps.extend(build_steps_for_scope(scope, _markdown_post_scope_builders()))
    steps.append(
        make_step(
            'Check opaque stage markers',
            build_module_command(_OPAQUE_STAGE_MARKERS),
        )
    )
    steps.extend(_build_prose_steps(scope))
    return steps


def build_doc_links_steps(
    *,
    rel_docs: Sequence[str],
    doc_jobs: Optional[int],
    markdown_root: Optional[str],
) -> List[Step]:
    """Build doc-link steps, chunking explicit path scopes when needed."""
    return build_chunked_steps(
        'Check markdown links',
        rel_docs,
        lambda chunk: _build_doc_links_command(
            chunk,
            doc_jobs=doc_jobs,
            markdown_root=markdown_root,
        ),
    )


def build_lychee_steps(
    *,
    label: str,
    rel_docs: Sequence[str],
    rel_all: Sequence[str],
    include_fragments: bool = False,
    file_only: bool = False,
) -> List[Step]:
    """Build lychee steps with Windows-safe path batching."""
    raw_targets = list(rel_docs) if rel_docs else list(rel_all)
    targets = [target for target in raw_targets if not _is_lychee_excluded_target(target)]
    if not targets:
        return []
    return build_chunked_steps(
        label,
        targets,
        lambda chunk: _build_lychee_command(
            rel_docs=chunk if rel_docs else [],
            rel_all=chunk if not rel_docs else [],
            include_fragments=include_fragments,
            file_only=file_only,
        ),
    )


def build_mermaid_steps(
    *,
    rel_docs: Sequence[str],
    rel_all: Sequence[str],
    mermaid_jobs: OptionalInt,
    mermaid_cache: OptionalBool,
    mermaid_config: OptionalStr,
    path_limited: bool,
) -> List[Step]:
    """Build Mermaid render steps with Windows-safe batching."""
    if path_limited:
        targets = list(rel_all) if rel_all else list(rel_docs)
        return build_chunked_steps(
            'Check Mermaid render',
            targets,
            lambda chunk: _build_mermaid_command(
                [] if rel_all else chunk,
                rel_all=chunk if rel_all else [],
                mermaid_jobs=mermaid_jobs,
                mermaid_cache=mermaid_cache,
                mermaid_config=mermaid_config,
                path_limited=path_limited,
            ),
        )
    return build_chunked_steps(
        'Check Mermaid render',
        rel_docs,
        lambda chunk: _build_mermaid_command(
            chunk,
            rel_all=[],
            mermaid_jobs=mermaid_jobs,
            mermaid_cache=mermaid_cache,
            mermaid_config=mermaid_config,
            path_limited=path_limited,
        ),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _build_mdformat_command(rel_all: Sequence[str]) -> List[str]:
    return build_module_command(_MARKDOWN_FORMAT_RUN, '--check', '--include-ssot', *list(rel_all))


def _markdown_scope_builders() -> Sequence[Tuple[str, ScopeCommandBuilder]]:
    return (
        (
            'Check doc filename casing',
            lambda chunk: build_docs_governance_check_command(_MARKDOWN_FILENAME_CASING, *chunk),
        ),
        (
            'Check markdown line breaks',
            lambda chunk: build_docs_content_check_command(_CONTENT_MARKDOWN_LINE_BREAKS, *chunk),
        ),
        (
            'Check markdown EOF',
            lambda chunk: build_docs_tool_command(_MARKDOWN_EOF, '--check', *chunk),
        ),
        ('Check markdown format (mdformat)', _build_mdformat_command),
        (
            'Check markdown format idempotence',
            lambda chunk: build_docs_quality_check_command(
                _QUALITY_MARKDOWN_FORMAT_IDEMPOTENCE, *chunk
            ),
        ),
        (
            'Check markdown math formulas',
            lambda chunk: build_docs_content_check_command(_CONTENT_MARKDOWN_MATH_FORMULAS, *chunk),
        ),
        (
            'Check markdown format',
            lambda chunk: build_docs_quality_check_command(_QUALITY_MARKDOWN_FORMAT, *chunk),
        ),
        (
            'Check markdown structure',
            lambda chunk: build_docs_content_check_command(_CONTENT_MARKDOWN_STRUCTURE, *chunk),
        ),
        (
            'Check markdown native syntax',
            lambda chunk: build_docs_content_check_command(_CONTENT_NATIVE_MARKDOWN, *chunk),
        ),
    )


def _markdown_post_scope_builders() -> Sequence[Tuple[str, ScopeCommandBuilder]]:
    return (
        (
            'Check compact metric lines',
            lambda chunk: build_docs_tool_command(_DOC_COMPACT_METRICS, '--check', *chunk),
        ),
        (
            'Check doc freshness',
            lambda chunk: build_docs_quality_check_command(_QUALITY_DOC_FRESHNESS, *chunk),
        ),
        (
            'Check doc module commands',
            lambda chunk: build_docs_content_check_command(_CONTENT_DOC_MODULES, *chunk),
        ),
        (
            'Check doc imports',
            lambda chunk: build_docs_content_check_command(_CONTENT_DOC_IMPORTS, *chunk),
        ),
        ('Check markdown lint', build_markdownlint_command),
    )


def _build_doc_links_command(
    rel_docs: Sequence[str],
    *,
    doc_jobs: Optional[int],
    markdown_root: Optional[str],
) -> List[str]:
    command = build_docs_governance_check_command(_DOC_PATH_GUIDANCE)
    del doc_jobs, markdown_root
    if rel_docs:
        command.extend(rel_docs)
    return command


def _build_lychee_command(
    *,
    rel_docs: Sequence[str],
    rel_all: Sequence[str],
    include_fragments: bool = False,
    file_only: bool = False,
) -> List[str]:
    exe = require_executable(
        'lychee',
        install_hint='Install lychee to enable external link checks.',
    )
    if not exe:
        return [
            sys.executable,
            '-c',
            "print('lychee is not available; skipping lychee link checks for this run')",
        ]
    targets = (
        list(rel_docs) if rel_docs else list(rel_all) if rel_all else list(DOC_CHECKS_LYCHEE_SCOPE)
    )
    command = [exe, '--config', _LYCHEE_CONFIG]
    if file_only:
        command.extend(['--scheme', 'file'])
    if include_fragments:
        command.append('--include-fragments')
    command.extend(targets)
    return command


def _is_lychee_excluded_target(target: str) -> bool:
    normalized = normalize_repo_path(target)
    if not normalized:
        return True
    return any(part in _LYCHEE_EXCLUDED_PATH_PARTS for part in normalized.split('/'))


def _build_mermaid_command(
    rel_docs: Sequence[str],
    *,
    rel_all: Sequence[str],
    mermaid_jobs: OptionalInt,
    mermaid_cache: OptionalBool,
    mermaid_config: OptionalStr,
    path_limited: bool,
) -> List[str]:
    targets = list(rel_docs)
    root = DOCS_DIRNAME
    if path_limited and rel_all:
        targets = list(rel_all)
        root = '.'
    command = build_docs_quality_check_command('mermaid-render', '--root', root)
    if mermaid_jobs is not None:
        command.extend(['--jobs', str(mermaid_jobs)])
    if mermaid_cache is not None:
        command.append('--cache' if mermaid_cache else '--no-cache')
    if mermaid_config is not None:
        command.extend(['--mermaid-config', mermaid_config])
    if path_limited and targets:
        command.append('--forbid-inline-neutral-theme')
    if targets:
        command.extend(targets)
    return command


def _build_prose_steps(rel_all: Sequence[str]) -> List[Step]:
    steps = []
    if _has_codespell():
        steps.extend(
            build_chunked_steps(
                'Check spelling (codespell)',
                rel_all,
                _build_codespell_command,
            )
        )
    if vale_runtime.has_vale():
        steps.extend(
            build_chunked_steps(
                'Check prose lint (vale)',
                rel_all,
                _build_vale_command,
            )
        )
    return steps


def _build_codespell_command(rel_all: Sequence[str]) -> List[str]:
    targets = list(rel_all) if rel_all else list(DOC_CHECKS_CODESPELL_SCOPE)
    executable = require_executable('codespell', install_hint='Install codespell first.')
    return [executable or 'codespell', '--config', str(CODESPELL_CONFIG), *targets]


def _build_vale_command(rel_all: Sequence[str]) -> List[str]:
    command = build_module_command(_VALE_RUN, '--include-ssot')
    if rel_all:
        command.extend(rel_all)
    return command


def _has_codespell() -> bool:
    return bool(find_executable('codespell'))

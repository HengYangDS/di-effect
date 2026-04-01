"""Doc check command plan helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import os
import sys
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_tooling.docs.paths import DOCS_DIRNAME
from di_effect_tooling.docs.paths import SSOT_DIRNAME
from di_effect_tooling.lint.gate_policy import DOC_CHECKS_CODESPELL_SCOPE
from di_effect_tooling.lint.gate_policy import DOC_CHECKS_LOCAL_ANCHORS_ENABLED
from di_effect_tooling.lint.gate_policy import DOC_CHECKS_LOCAL_ANCHORS_FILE_ONLY
from di_effect_tooling.lint.gate_policy import DOC_CHECKS_LOCAL_ANCHORS_INCLUDE_FRAGMENTS
from di_effect_tooling.lint.gate_policy import DOC_CHECKS_LYCHEE_SCOPE
from di_effect_tooling.lint.paths import CODESPELL_CONFIG
from di_effect_tooling.lint.vale_runtime import has_vale as has_vale_runtime
from di_effect_tooling.process.commands import build_module_command
from di_effect_tooling.process.commands import find_executable
from di_effect_tooling.process.commands import require_executable
from di_effect_tooling.repo.doc_naming_policy import DOC_NAMING_GOVERNED_ROOT
from di_effect_tooling.repo.docs_artifact_defaults import DOCS_LINKCHECK_DIR
from scripts.run import doc_checks_markdown_lint

# ============================================================================
# Config
# ============================================================================

SSOT_ROOT = '{0}/{1}'.format(DOCS_DIRNAME, SSOT_DIRNAME)

MARKDOWN_LINE_BREAKS = 'scripts.checks.check_markdown_line_breaks'
MARKDOWN_EOF = 'scripts.maintenance.normalize_markdown_eof'
MARKDOWN_FORMAT = 'scripts.checks.check_markdown_format'
MARKDOWN_FORMAT_IDEMPOTENCE = 'scripts.checks.check_markdown_format_idempotence'
MARKDOWN_MATH_FORMULAS = 'scripts.checks.check_markdown_math_formulas'
MARKDOWN_STRUCTURE = 'scripts.checks.check_markdown_structure'
MARKDOWN_NATIVE = 'scripts.checks.check_doc_native_markdown'
MARKDOWN_FILENAME_CASING = 'scripts.checks.check_doc_filename_casing'
DOC_MODULES = 'scripts.checks.check_doc_modules'
DOC_IMPORTS = 'scripts.checks.check_doc_imports'
OPAQUE_STAGE_MARKERS = 'scripts.checks.check_opaque_stage_markers'
MARKDOWN_LINT = 'scripts.checks.check_markdown_lint'
DOC_FRESHNESS = 'scripts.checks.check_doc_freshness'
DOC_AUTO_BLOCKS = 'scripts.maintenance.update_doc_auto_blocks'
DOC_REFERENCE_BREAKS = 'scripts.maintenance.normalize_markdown_reference_breaks'
DOC_COMPACT_METRICS = 'scripts.maintenance.normalize_markdown_compact_metrics'
VALE_RUN = 'scripts.run.run_vale'

CODESPELL_MODULE = 'codespell_lib'
DOCS_SCOPE = DOC_CHECKS_CODESPELL_SCOPE
LYCHEE_SCOPE = DOC_CHECKS_LYCHEE_SCOPE
LYCHEE_CONFIG = '.config/tooling/docs/lychee.toml'

DOC_LINKS = 'scripts.lint.check_doc_links'
MERMAID_RENDER = 'scripts.checks.check_mermaid_render'

DOC_FORMAT = 'scripts.checks.check_doc_format'
SSOT_METADATA = 'scripts.checks.check_ssot_metadata'
DOC_NAMING = 'scripts.checks.check_doc_naming'
DOC_PATH_GUIDANCE = 'scripts.checks.check_doc_path_guidance'
DOC_REGISTRY = 'scripts.checks.check_doc_registry'
DOC_DEPTH = 'scripts.checks.check_doc_depth'
DOC_ORPHAN = 'scripts.checks.check_doc_orphan'
DOC_SIZE = 'scripts.checks.check_doc_size'
DOC_ANCHORS = 'scripts.checks.check_doc_anchors'
NO_CJK = 'scripts.checks.check_no_cjk'
DOC_CONTRACTS = 'scripts.checks.check_doc_contracts'
DOC_UNIQUENESS = 'scripts.checks.check_doc_uniqueness'
ACTIVE_DOC_SPEC_LINKS = 'scripts.checks.check_active_doc_spec_links'
AGENT_BACKEND_CONTRACT = 'scripts.checks.check_agent_backend_contract'
AGENT_GUIDE_CONTRACT = 'scripts.checks.check_agent_guide_contract'

DOCS_LINKCHECK = 'scripts.run.run_docs'

MAX_INLINE_DOC_CHARS = 6000
MAX_INLINE_DOC_COUNT = 200
LYCHEE_EXCLUDED_PATH_PARTS = frozenset(
    {
        '.git',
        '.tox',
        '.venv',
        '_generated',
        'build',
        'dist',
        'node_modules',
        'var',
        'venv',
    }
)
DOC_PATH_GUIDANCE_EXACT_PATHS = frozenset({'AGENTS.md', 'README.md'})
DOC_PATH_GUIDANCE_PREFIXES = (
    'docs/',
    'examples/',
    'openspec/',
    'rules/',
    'skills/',
    'tools/',
)
AGENT_BACKEND_CONTRACT_EXACT_PATHS = frozenset({'AGENTS.md', 'README.md'})
AGENT_BACKEND_CONTRACT_PREFIXES = (
    'docs/guides/',
    'docs/dec/',
    'openspec/changes/',
    'openspec/specs/',
    'rules/agents/',
    'skills/',
    'tools/mcp/',
)
AGENT_GUIDE_CONTRACT_EXACT_PATHS = frozenset({'AGENTS.md', 'rules/README.md'})
AGENT_GUIDE_CONTRACT_PREFIXES = ('rules/agents/',)

# ============================================================================
# Helpers
# ============================================================================


def _build_doc_check_steps(  # noqa: PLR0913 - explicit configuration
    *,
    rel_all: Sequence[str],
    rel_docs: Sequence[str],
    rel_ssot: Sequence[str],
    doc_jobs: Optional[int],
    mermaid_jobs: Optional[int],
    mermaid_cache: Optional[bool],
    mermaid_config: Optional[str],
    markdown_root: Optional[str],
    docs_linkcheck_output: Optional[str],
    include_ssot: bool,
    include_linkcheck: bool,
    path_limited: bool,
    ssot_mode: str = 'full',
) -> List[Dict[str, List[str]]]:
    """Build the ordered doc-check command plan.

    Args:
        rel_all (Sequence[str]): All changed doc-relative paths.
        rel_docs (Sequence[str]): Changed docs paths.
        rel_ssot (Sequence[str]): Changed SSOT doc paths.
        doc_jobs (Optional[int]): Parallel job count for doc checks.
        mermaid_jobs (Optional[int]): Parallel job count for Mermaid rendering.
        mermaid_cache (Optional[bool]): Whether to enable Mermaid cache.
        mermaid_config (Optional[str]): Optional Mermaid config path.
        markdown_root (Optional[str]): Markdown root override.
        docs_linkcheck_output (Optional[str]): Output directory for linkcheck.
        include_ssot (bool): Whether to include SSOT checks.
        include_linkcheck (bool): Whether to include Sphinx linkcheck.
        path_limited (bool): Whether the scope is limited by path selection.
        ssot_mode (str): SSOT mode ("full" or "fast").

    Returns:
        List[Dict[str, List[str]]]: Ordered list of step descriptors.
    """
    steps = _build_markdown_steps(rel_all)

    if not path_limited or rel_docs or rel_all:
        steps.extend(
            _build_mermaid_steps(
                rel_docs=rel_docs,
                rel_all=rel_all,
                mermaid_jobs=mermaid_jobs,
                mermaid_cache=mermaid_cache,
                mermaid_config=mermaid_config,
                path_limited=path_limited,
            )
        )
    if not path_limited or rel_docs:
        steps.extend(
            _build_doc_links_steps(
                rel_docs=rel_docs,
                doc_jobs=doc_jobs,
                markdown_root=markdown_root,
            )
        )
        if not path_limited:
            steps.append(
                _make_step(
                    'Check doc depth',
                    build_module_command(
                        DOC_DEPTH,
                        '--root',
                        DOCS_DIRNAME,
                    ),
                )
            )
            steps.append(
                _make_step(
                    'Check doc orphans',
                    build_module_command(
                        DOC_ORPHAN,
                        '--registry',
                        '{0}/_meta/registry.toml'.format(DOCS_DIRNAME),
                        '--zones',
                        DOCS_DIRNAME,
                    ),
                )
            )
        steps.extend(
            _build_chunked_steps(
                'Check active doc/spec links',
                rel_docs,
                lambda chunk: build_module_command(ACTIVE_DOC_SPEC_LINKS, *chunk),
            )
        )
        steps.extend(
            _build_chunked_steps(
                'Check doc naming',
                rel_docs,
                lambda chunk: build_module_command(
                    DOC_NAMING,
                    '--root',
                    DOC_NAMING_GOVERNED_ROOT,
                    *chunk,
                ),
            )
        )
    if _scope_touches_repo_guidance(
        rel_all,
        exact_paths=DOC_PATH_GUIDANCE_EXACT_PATHS,
        prefixes=DOC_PATH_GUIDANCE_PREFIXES,
    ):
        steps.extend(
            _build_chunked_steps(
                'Check doc path guidance',
                rel_all,
                lambda chunk: build_module_command(DOC_PATH_GUIDANCE, *chunk),
            )
        )
    if _scope_touches_repo_guidance(
        rel_all,
        exact_paths=AGENT_BACKEND_CONTRACT_EXACT_PATHS,
        prefixes=AGENT_BACKEND_CONTRACT_PREFIXES,
    ):
        steps.append(
            _make_step(
                'Check agent backend contract',
                build_module_command(AGENT_BACKEND_CONTRACT),
            )
        )
    if _scope_touches_repo_guidance(
        rel_all,
        exact_paths=AGENT_GUIDE_CONTRACT_EXACT_PATHS,
        prefixes=AGENT_GUIDE_CONTRACT_PREFIXES,
    ):
        steps.append(
            _make_step(
                'Check agent guide contract',
                build_module_command(AGENT_GUIDE_CONTRACT),
            )
        )

    if include_ssot and (not path_limited or rel_ssot):
        if ssot_mode == 'fast':
            steps.extend(_build_ssot_fast_steps(rel_ssot, doc_jobs=doc_jobs))
        else:
            steps.extend(_build_ssot_steps(rel_ssot, doc_jobs=doc_jobs))

    steps.extend(
        _build_lychee_steps(
            label='Check external links (lychee)',
            rel_docs=rel_docs,
            rel_all=rel_all,
        )
    )
    if DOC_CHECKS_LOCAL_ANCHORS_ENABLED:
        steps.extend(
            _build_lychee_steps(
                label='Check local anchors (lychee)',
                rel_docs=rel_docs,
                rel_all=rel_all,
                include_fragments=DOC_CHECKS_LOCAL_ANCHORS_INCLUDE_FRAGMENTS,
                file_only=DOC_CHECKS_LOCAL_ANCHORS_FILE_ONLY,
            )
        )

    if include_linkcheck:
        if docs_linkcheck_output is None:
            docs_linkcheck_output = DOCS_LINKCHECK_DIR
        steps.append(
            _make_step(
                'Sphinx linkcheck',
                _build_linkcheck_command(docs_linkcheck_output),
            )
        )

    return steps


_LEGACY_PATCH_SURFACES = {
    'build_doc_check_steps': _build_doc_check_steps,
}


def __getattr__(name: str):
    """Expose stable doc-check patch surfaces without top-level alias shims."""
    try:
        return _LEGACY_PATCH_SURFACES[name]
    except KeyError as exc:
        raise AttributeError(name) from exc


def _build_markdownlint_command(*args, **kwargs):  # noqa: ANN202, ANN001
    """Return the markdownlint command through the stable private patch surface."""
    return doc_checks_markdown_lint._build_markdownlint_command(*args, **kwargs)


def _make_step(label: str, command: List[str]) -> Dict[str, List[str]]:
    """Return a standardized step mapping."""
    return {'label': label, 'command': command}


def _should_chunk_scope(paths: Sequence[str]) -> bool:
    """Return True when Windows command length limits are at risk."""
    if os.name != 'nt':
        return False
    if not paths:
        return False
    total_chars = sum(len(item) + 1 for item in paths)
    # Windows command-line length limit is ~8191; stay comfortably below.
    return total_chars > MAX_INLINE_DOC_CHARS or len(paths) > MAX_INLINE_DOC_COUNT


def _iter_scope_chunks(paths: Sequence[str]) -> List[List[str]]:
    """Split one path scope into deterministic Windows-safe batches."""
    items = list(paths)
    if not items:
        return [[]]
    if not _should_chunk_scope(items):
        return [items]

    chunks: List[List[str]] = []
    chunk: List[str] = []
    chunk_chars = 0
    for item in items:
        item_chars = len(item) + 1
        if chunk and (
            len(chunk) >= MAX_INLINE_DOC_COUNT or chunk_chars + item_chars > MAX_INLINE_DOC_CHARS
        ):
            chunks.append(chunk)
            chunk = []
            chunk_chars = 0
        chunk.append(item)
        chunk_chars += item_chars
    if chunk:
        chunks.append(chunk)
    return chunks


def _build_chunked_steps(
    label: str,
    scope: Sequence[str],
    command_builder: Callable[[List[str]], List[str]],
) -> List[Dict[str, List[str]]]:
    """Build one or more steps for a scope, preserving path-limited semantics."""
    chunks = _iter_scope_chunks(scope)
    total = len(chunks)
    return [
        _make_step(
            label if total == 1 else '{0} [{1}/{2}]'.format(label, index, total),
            command_builder(chunk),
        )
        for index, chunk in enumerate(chunks, start=1)
    ]


def _scope_touches_repo_guidance(
    scope: Sequence[str],
    *,
    exact_paths: Sequence[str],
    prefixes: Sequence[str],
) -> bool:
    """Return True when one markdown scope intersects a repo-wide guidance surface."""
    exact = frozenset(str(path).replace('\\', '/').strip().lstrip('./') for path in exact_paths)
    normalized_prefixes = tuple(
        str(prefix).replace('\\', '/').strip().lstrip('./') for prefix in prefixes
    )
    for item in scope:
        normalized = str(item or '').replace('\\', '/').strip().lstrip('./')
        if not normalized:
            continue
        if normalized in exact:
            return True
        if any(normalized.startswith(prefix) for prefix in normalized_prefixes):
            return True
    return False


def _build_markdown_steps(rel_all: Sequence[str]) -> List[Dict[str, List[str]]]:
    """Build markdown-related check steps."""
    suffix = list(rel_all) if rel_all else []
    steps: List[Dict[str, List[str]]] = []
    steps.extend(
        _build_chunked_steps(
            'Check doc filename casing',
            suffix,
            lambda chunk: build_module_command(MARKDOWN_FILENAME_CASING, *chunk),
        )
    )
    steps.extend(
        _build_chunked_steps(
            'Check markdown line breaks',
            suffix,
            lambda chunk: build_module_command(MARKDOWN_LINE_BREAKS, *chunk),
        )
    )
    steps.extend(
        _build_chunked_steps(
            'Check markdown EOF',
            suffix,
            lambda chunk: build_module_command(MARKDOWN_EOF, '--check', *chunk),
        )
    )
    steps.extend(
        _build_chunked_steps(
            'Check markdown format (mdformat)',
            suffix,
            _build_mdformat_command,
        )
    )
    steps.extend(
        _build_chunked_steps(
            'Check markdown format idempotence',
            suffix,
            lambda chunk: build_module_command(MARKDOWN_FORMAT_IDEMPOTENCE, *chunk),
        )
    )
    steps.extend(
        _build_chunked_steps(
            'Check markdown math formulas',
            suffix,
            lambda chunk: build_module_command(MARKDOWN_MATH_FORMULAS, *chunk),
        )
    )
    steps.extend(
        _build_chunked_steps(
            'Check markdown format',
            suffix,
            lambda chunk: build_module_command(MARKDOWN_FORMAT, *chunk),
        )
    )
    steps.extend(
        _build_chunked_steps(
            'Check markdown structure',
            suffix,
            lambda chunk: build_module_command(MARKDOWN_STRUCTURE, *chunk),
        )
    )
    steps.extend(
        _build_chunked_steps(
            'Check markdown native syntax',
            suffix,
            lambda chunk: build_module_command(MARKDOWN_NATIVE, *chunk),
        )
    )
    steps.append(
        _make_step(
            'Check doc auto blocks',
            build_module_command(DOC_AUTO_BLOCKS, '--check'),
        )
    )
    steps.append(
        _make_step(
            'Check reference breaks',
            build_module_command(DOC_REFERENCE_BREAKS, '--check'),
        )
    )
    steps.extend(
        _build_chunked_steps(
            'Check compact metric lines',
            suffix,
            lambda chunk: build_module_command(DOC_COMPACT_METRICS, '--check', *chunk),
        )
    )
    steps.extend(
        _build_chunked_steps(
            'Check doc freshness',
            suffix,
            lambda chunk: build_module_command(DOC_FRESHNESS, *chunk),
        )
    )
    steps.extend(
        _build_chunked_steps(
            'Check doc module commands',
            suffix,
            lambda chunk: build_module_command(DOC_MODULES, *chunk),
        )
    )
    steps.extend(
        _build_chunked_steps(
            'Check doc imports',
            suffix,
            lambda chunk: build_module_command(DOC_IMPORTS, *chunk),
        )
    )
    steps.append(
        _make_step(
            'Check opaque stage markers',
            build_module_command(OPAQUE_STAGE_MARKERS),
        )
    )
    steps.extend(
        _build_chunked_steps(
            'Check markdown lint',
            suffix,
            _build_markdownlint_command,
        )
    )
    steps.extend(_build_prose_steps(suffix))
    return steps


def _build_mdformat_command(rel_all: Sequence[str]) -> List[str]:
    """Build the mdformat check command."""
    return build_module_command(
        'scripts.run.run_markdown_format',
        '--check',
        '--include-ssot',
        *list(rel_all),
    )


def _build_prose_steps(rel_all: Sequence[str]) -> List[Dict[str, List[str]]]:
    """Build prose checking steps."""
    steps: List[Dict[str, List[str]]] = []
    if _has_codespell():
        steps.extend(
            _build_chunked_steps(
                'Check spelling (codespell)',
                rel_all,
                _build_codespell_command,
            )
        )
    if _has_vale():
        steps.extend(
            _build_chunked_steps(
                'Check prose lint (vale)',
                rel_all,
                _build_vale_command,
            )
        )
    return steps


def _build_codespell_command(rel_all: Sequence[str]) -> Optional[List[str]]:
    """Build the codespell command if available."""
    if not _has_codespell():
        return None
    targets = list(rel_all) if rel_all else list(DOCS_SCOPE)
    exe = find_executable('codespell')
    if exe:
        return [exe, '--config', str(CODESPELL_CONFIG), *targets]
    return build_module_command(CODESPELL_MODULE, '--config', str(CODESPELL_CONFIG), *targets)


def _build_vale_command(rel_all: Sequence[str]) -> Optional[List[str]]:
    """Build the vale command if available."""
    if not _has_vale():
        return None
    command = build_module_command(VALE_RUN, '--include-ssot')
    if rel_all:
        command.extend(rel_all)
    return command


def _has_codespell() -> bool:
    """Return True when codespell is available."""
    if find_executable('codespell'):
        return True
    return importlib.util.find_spec(CODESPELL_MODULE) is not None


def _has_vale() -> bool:
    """Return True when vale is available."""
    return has_vale_runtime()


def _build_doc_links_command(
    rel_docs: Sequence[str],
    *,
    doc_jobs: Optional[int],
    markdown_root: Optional[str],
) -> List[str]:
    """Build the doc links checking command."""
    command = build_module_command(DOC_LINKS)
    if doc_jobs is not None:
        command.extend(['--jobs', str(doc_jobs)])
    if rel_docs:
        command.extend(rel_docs)
        return command
    if markdown_root:
        command.extend(['--root', markdown_root])
    return command


def _build_doc_links_steps(
    *,
    rel_docs: Sequence[str],
    doc_jobs: Optional[int],
    markdown_root: Optional[str],
) -> List[Dict[str, List[str]]]:
    """Build doc link steps, chunking explicit path scopes when needed."""
    return _build_chunked_steps(
        'Check markdown links',
        rel_docs,
        lambda chunk: _build_doc_links_command(
            chunk,
            doc_jobs=doc_jobs,
            markdown_root=markdown_root,
        ),
    )


def _build_lychee_command(
    *,
    rel_docs: Sequence[str],
    rel_all: Sequence[str],
    include_fragments: bool = False,
    file_only: bool = False,
) -> Optional[List[str]]:
    """Build the lychee link-check command."""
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
    targets = list(rel_docs) if rel_docs else list(rel_all) if rel_all else list(LYCHEE_SCOPE)
    if not targets:
        return None
    command = [exe, '--config', LYCHEE_CONFIG]
    if file_only:
        command.extend(['--scheme', 'file'])
    if include_fragments:
        command.append('--include-fragments')
    command.extend(targets)
    return command


def _build_lychee_steps(
    *,
    label: str,
    rel_docs: Sequence[str],
    rel_all: Sequence[str],
    include_fragments: bool = False,
    file_only: bool = False,
) -> List[Dict[str, List[str]]]:
    """Build lychee steps with Windows-safe path batching."""
    raw_targets = list(rel_docs) if rel_docs else list(rel_all)
    targets = [target for target in raw_targets if not _is_lychee_excluded_target(target)]
    if not targets:
        return []
    return _build_chunked_steps(
        label,
        targets,
        lambda chunk: _build_lychee_command(
            rel_docs=chunk if rel_docs else [],
            rel_all=chunk if not rel_docs else [],
            include_fragments=include_fragments,
            file_only=file_only,
        ),
    )


def _is_lychee_excluded_target(target: str) -> bool:
    """Return whether an explicit lychee target is excluded by policy."""
    normalized = str(target or '').replace('\\', '/').strip().lstrip('./')
    if not normalized:
        return True
    return any(part in LYCHEE_EXCLUDED_PATH_PARTS for part in normalized.split('/'))


def _build_mermaid_command(
    rel_docs: Sequence[str],
    *,
    rel_all: Sequence[str],
    mermaid_jobs: Optional[int],
    mermaid_cache: Optional[bool],
    mermaid_config: Optional[str],
    path_limited: bool,
) -> List[str]:
    """Build the mermaid render command."""
    targets = list(rel_docs)
    root = DOCS_DIRNAME
    if path_limited and rel_all:
        targets = list(rel_all)
        root = '.'
    command = build_module_command(MERMAID_RENDER, '--root', root)
    if mermaid_jobs is not None:
        command.extend(['--jobs', str(mermaid_jobs)])
    if mermaid_cache is not None:
        command.append('--cache' if mermaid_cache else '--no-cache')
    if mermaid_config is not None:
        command.extend(['--mermaid-config', mermaid_config])
    if path_limited and targets:
        command.append('--forbid-legacy-neutral-theme')
    if targets:
        command.extend(targets)
    return command


def _build_mermaid_steps(
    *,
    rel_docs: Sequence[str],
    rel_all: Sequence[str],
    mermaid_jobs: Optional[int],
    mermaid_cache: Optional[bool],
    mermaid_config: Optional[str],
    path_limited: bool,
) -> List[Dict[str, List[str]]]:
    """Build Mermaid render steps with Windows-safe batching."""
    if path_limited:
        targets = list(rel_all) if rel_all else list(rel_docs)
        return _build_chunked_steps(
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
    return _build_chunked_steps(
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


def _build_ssot_steps(
    rel_ssot: Sequence[str],
    *,
    doc_jobs: Optional[int],
) -> List[Dict[str, List[str]]]:
    """Build full SSOT doc-check steps."""
    job_args = ['--jobs', str(doc_jobs)] if doc_jobs is not None else []
    suffix = list(rel_ssot) if rel_ssot else []
    steps: List[Dict[str, List[str]]] = []
    steps.extend(
        _build_chunked_steps(
            'Check SSOT doc format',
            suffix,
            lambda chunk: build_module_command(DOC_FORMAT, *job_args, *chunk),
        )
    )
    steps.extend(
        _build_chunked_steps(
            'Check SSOT metadata',
            suffix,
            lambda chunk: build_module_command(SSOT_METADATA, *chunk),
        )
    )
    steps.extend(
        _build_chunked_steps(
            'Check SSOT registry',
            suffix,
            lambda chunk: build_module_command(DOC_REGISTRY, *chunk),
        )
    )
    steps.extend(
        _build_chunked_steps(
            'Check SSOT size',
            suffix,
            lambda chunk: build_module_command(DOC_SIZE, *job_args, *chunk),
        )
    )
    steps.extend(
        _build_chunked_steps(
            'Check SSOT anchors',
            suffix,
            lambda chunk: build_module_command(DOC_ANCHORS, '--root', SSOT_ROOT, *chunk),
        )
    )
    steps.extend(
        _build_chunked_steps(
            'Check CJK in SSOT docs',
            suffix,
            lambda chunk: build_module_command(NO_CJK, *chunk),
        )
    )
    steps.extend(
        _build_chunked_steps(
            'Check DocOS contracts (warn-only)',
            suffix,
            lambda chunk: build_module_command(
                DOC_CONTRACTS,
                '--root',
                DOCS_DIRNAME,
                '--warn-only',
                *chunk,
            ),
        )
    )
    steps.extend(
        _build_chunked_steps(
            'Check DocOS uniqueness (warn-only)',
            suffix,
            lambda chunk: build_module_command(
                DOC_UNIQUENESS,
                '--root',
                DOCS_DIRNAME,
                '--warn-only',
                *chunk,
            ),
        )
    )
    return steps


def _build_ssot_fast_steps(
    rel_ssot: Sequence[str],
    *,
    doc_jobs: Optional[int],
) -> List[Dict[str, List[str]]]:
    """Build fast SSOT doc-check steps."""
    job_args = ['--jobs', str(doc_jobs)] if doc_jobs is not None else []
    suffix = list(rel_ssot) if rel_ssot else []
    steps: List[Dict[str, List[str]]] = []
    steps.extend(
        _build_chunked_steps(
            'SSOT doc format (warn-only)',
            suffix,
            lambda chunk: build_module_command(DOC_FORMAT, '--warn-only', *job_args, *chunk),
        )
    )
    steps.extend(
        _build_chunked_steps(
            'SSOT doc size (warn-only)',
            suffix,
            lambda chunk: build_module_command(DOC_SIZE, '--warn-only', *job_args, *chunk),
        )
    )
    return steps


def _build_linkcheck_command(output_dir: str) -> List[str]:
    """Build the Sphinx linkcheck command."""
    return build_module_command(
        DOCS_LINKCHECK,
        '--builder',
        'linkcheck',
        '--output-dir',
        output_dir,
        '--no-ssot-counts',
    )

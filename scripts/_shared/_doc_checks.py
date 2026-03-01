"""Doc check command plan helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import os
import sys
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from scripts._shared._doc_utils import DOCS_DIRNAME
from scripts._shared._doc_utils import SSOT_DIRNAME
from scripts._shared._lint_paths import CODESPELL_CONFIG
from scripts._shared._lint_paths import MARKDOWNLINT_CONFIG
from scripts._shared._tooling import build_module_command
from scripts._shared._tooling import find_executable
from scripts._shared._tooling import require_executable

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_doc_check_steps',
]

# ============================================================================
# Config
# ============================================================================

SSOT_ROOT = '{0}/{1}'.format(DOCS_DIRNAME, SSOT_DIRNAME)

MARKDOWN_LINE_BREAKS = 'scripts.checks.check_markdown_line_breaks'
MARKDOWN_EOF = 'scripts.maintenance.normalize_markdown_eof'
MARKDOWN_FORMAT = 'scripts.checks.check_markdown_format'
MARKDOWN_STRUCTURE = 'scripts.checks.check_markdown_structure'
MARKDOWN_NATIVE = 'scripts.checks.check_doc_native_markdown'
DOC_MODULES = 'scripts.checks.check_doc_modules'
MARKDOWN_LINT = 'scripts.checks.check_markdown_lint'
DOC_FRESHNESS = 'scripts.checks.check_doc_freshness'
DOC_AUTO_BLOCKS = 'scripts.maintenance.update_doc_auto_blocks'
DOC_REFERENCE_BREAKS = 'scripts.maintenance.normalize_markdown_reference_breaks'
VALE_RUN = 'scripts.run.run_vale'

CODESPELL_MODULE = 'codespell_lib'
DOCS_SCOPE = ('docs', 'rules')
LYCHEE_CONFIG = '.config/tooling/docs/lychee.toml'

DOC_LINKS = 'scripts.lint.check_doc_links'
MERMAID_RENDER = 'scripts.checks.check_mermaid_render'

DOC_FORMAT = 'scripts.checks.check_doc_format'
SSOT_METADATA = 'scripts.checks.check_ssot_metadata'
DOC_NAMING = 'scripts.checks.check_doc_naming'
DOC_REGISTRY = 'scripts.checks.check_doc_registry'
DOC_SIZE = 'scripts.checks.check_doc_size'
DOC_ANCHORS = 'scripts.checks.check_doc_anchors'
NO_CJK = 'scripts.checks.check_no_cjk'

DOCS_LINKCHECK = 'scripts.run.run_docs'

MAX_INLINE_DOC_CHARS = 6000
MAX_INLINE_DOC_COUNT = 200

# ============================================================================
# Public API
# ============================================================================


def build_doc_check_steps(  # noqa: PLR0913 - explicit configuration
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
    if _should_expand_scope(rel_all):
        rel_all = []
        rel_docs = []
        rel_ssot = []
        path_limited = False
    steps = _build_markdown_steps(rel_all)

    if not path_limited or rel_docs:
        steps.append(
            _make_step(
                'Check Mermaid render',
                _build_mermaid_command(
                    rel_docs,
                    mermaid_jobs=mermaid_jobs,
                    mermaid_cache=mermaid_cache,
                    mermaid_config=mermaid_config,
                ),
            )
        )
        steps.append(
            _make_step(
                'Check markdown links',
                _build_doc_links_command(
                    rel_docs,
                    doc_jobs=doc_jobs,
                    markdown_root=markdown_root,
                ),
            )
        )

    if include_ssot and (not path_limited or rel_ssot):
        if ssot_mode == 'fast':
            steps.extend(_build_ssot_fast_steps(rel_ssot, doc_jobs=doc_jobs))
        else:
            steps.extend(_build_ssot_steps(rel_ssot, doc_jobs=doc_jobs))

    lychee_command = _build_lychee_command(rel_docs=rel_docs, rel_all=rel_all)
    if lychee_command:
        steps.append(_make_step('Check external links (lychee)', lychee_command))

    if include_linkcheck:
        if docs_linkcheck_output is None:
            docs_linkcheck_output = 'var/artifacts/docs/linkcheck'
        steps.append(
            _make_step(
                'Sphinx linkcheck',
                _build_linkcheck_command(docs_linkcheck_output),
            )
        )

    return steps


# ============================================================================
# Helpers
# ============================================================================


def _make_step(label: str, command: List[str]) -> Dict[str, List[str]]:
    """Return a standardized step mapping.

    Args:
        label (str): Human-friendly step label.
        command (List[str]): Command arguments.

    Returns:
        Dict[str, List[str]]: Step mapping with label and command.
    """
    return {'label': label, 'command': command}


def _should_expand_scope(rel_all: Sequence[str]) -> bool:
    """Return True when Windows command length limits are at risk.

    Args:
        rel_all (Sequence[str]): Candidate path arguments.

    Returns:
        bool: Whether to expand scope to avoid length limits.
    """
    if os.name != 'nt':
        return False
    if not rel_all:
        return False
    total_chars = sum(len(item) for item in rel_all)
    # Windows command-line length limit is ~8191; stay comfortably below.
    return total_chars > MAX_INLINE_DOC_CHARS or len(rel_all) > MAX_INLINE_DOC_COUNT


def _build_markdown_steps(rel_all: Sequence[str]) -> List[Dict[str, List[str]]]:
    """Build markdown-related check steps.

    Args:
        rel_all (Sequence[str]): Changed paths to include.

    Returns:
        List[Dict[str, List[str]]]: Ordered markdown check steps.
    """
    suffix = list(rel_all) if rel_all else []
    steps = [
        _make_step(
            'Check markdown line breaks',
            build_module_command(MARKDOWN_LINE_BREAKS, *suffix),
        ),
        _make_step(
            'Check markdown EOF',
            build_module_command(MARKDOWN_EOF, '--check', *suffix),
        ),
        _make_step(
            'Check markdown format (mdformat)',
            _build_mdformat_command(suffix),
        ),
        _make_step(
            'Check markdown format',
            build_module_command(MARKDOWN_FORMAT, *suffix),
        ),
        _make_step(
            'Check markdown structure',
            build_module_command(MARKDOWN_STRUCTURE, *suffix),
        ),
        _make_step(
            'Check markdown native syntax',
            build_module_command(MARKDOWN_NATIVE, *suffix),
        ),
        _make_step(
            'Check doc auto blocks',
            build_module_command(DOC_AUTO_BLOCKS, '--check'),
        ),
        _make_step(
            'Check reference breaks',
            build_module_command(DOC_REFERENCE_BREAKS, '--check'),
        ),
        _make_step(
            'Check doc freshness',
            build_module_command(DOC_FRESHNESS, *suffix),
        ),
        _make_step(
            'Check doc module commands',
            build_module_command(DOC_MODULES, *suffix),
        ),
        _make_step(
            'Check markdown lint',
            _build_markdownlint_command(suffix),
        ),
    ]
    steps.extend(_build_prose_steps(suffix))
    return steps


def _build_mdformat_command(rel_all: Sequence[str]) -> List[str]:
    """Build the mdformat check command.

    Args:
        rel_all (Sequence[str]): Changed paths to include.

    Returns:
        List[str]: Command arguments.
    """
    return build_module_command(
        'scripts.run.run_markdown_format',
        '--check',
        '--include-ssot',
        *list(rel_all),
    )


def _build_markdownlint_command(rel_all: Sequence[str]) -> List[str]:
    """Build the markdownlint command with fallbacks.

    Args:
        rel_all (Sequence[str]): Changed paths to include.

    Returns:
        List[str]: Command arguments.
    """
    exe = find_executable('markdownlint-cli2')
    if exe and rel_all:
        return [exe, '--config', str(MARKDOWNLINT_CONFIG), *rel_all]
    return build_module_command(MARKDOWN_LINT, *list(rel_all))


def _build_prose_steps(rel_all: Sequence[str]) -> List[Dict[str, List[str]]]:
    """Build prose checking steps.

    Args:
        rel_all (Sequence[str]): Changed paths to include.

    Returns:
        List[Dict[str, List[str]]]: Ordered prose check steps.
    """
    steps: List[Dict[str, List[str]]] = []
    codespell_command = _build_codespell_command(rel_all)
    if codespell_command:
        steps.append(_make_step('Check spelling (codespell)', codespell_command))
    vale_command = _build_vale_command(rel_all)
    if vale_command:
        steps.append(_make_step('Check prose lint (vale)', vale_command))
    return steps


def _build_codespell_command(rel_all: Sequence[str]) -> Optional[List[str]]:
    """Build the codespell command if available.

    Args:
        rel_all (Sequence[str]): Changed paths to include.

    Returns:
        Optional[List[str]]: Command arguments or None if unavailable.
    """
    if not _has_codespell():
        return None
    targets = list(rel_all) if rel_all else list(DOCS_SCOPE)
    exe = find_executable('codespell')
    if exe:
        return [exe, '--config', str(CODESPELL_CONFIG), *targets]
    return build_module_command(CODESPELL_MODULE, '--config', str(CODESPELL_CONFIG), *targets)


def _build_vale_command(rel_all: Sequence[str]) -> Optional[List[str]]:
    """Build the vale command if available.

    Args:
        rel_all (Sequence[str]): Changed paths to include.

    Returns:
        Optional[List[str]]: Command arguments or None if unavailable.
    """
    if not _has_vale():
        return None
    command = build_module_command(VALE_RUN, '--include-ssot')
    if rel_all:
        command.extend(rel_all)
    return command


def _has_codespell() -> bool:
    """Return True when codespell is available.

    Returns:
        bool: Whether codespell is available.
    """
    if find_executable('codespell'):
        return True
    return importlib.util.find_spec(CODESPELL_MODULE) is not None


def _has_vale() -> bool:
    """Return True when vale is available.

    Returns:
        bool: Whether vale is available.
    """
    env_override = os.getenv('DI_EFFECT_VALE_BIN')
    if env_override:
        path = Path(env_override).expanduser()
        if path.exists():
            return True
    if find_executable('vale'):
        return True
    local_app = os.getenv('LOCALAPPDATA')
    if local_app:
        winget_link = Path(local_app) / 'Microsoft' / 'WinGet' / 'Links' / 'vale.exe'
        if winget_link.exists():
            return True
    return False


def _build_doc_links_command(
    rel_docs: Sequence[str],
    *,
    doc_jobs: Optional[int],
    markdown_root: Optional[str],
) -> List[str]:
    """Build the doc links checking command.

    Args:
        rel_docs (Sequence[str]): Changed docs paths.
        doc_jobs (Optional[int]): Parallel job count for doc links.
        markdown_root (Optional[str]): Markdown root override.

    Returns:
        List[str]: Command arguments.
    """
    command = build_module_command(DOC_LINKS)
    if doc_jobs is not None:
        command.extend(['--jobs', str(doc_jobs)])
    if rel_docs:
        command.extend(rel_docs)
        return command
    if markdown_root:
        command.extend(['--root', markdown_root])
    return command


def _build_lychee_command(
    *,
    rel_docs: Sequence[str],
    rel_all: Sequence[str],
) -> Optional[List[str]]:
    """Build the lychee link-check command.

    Args:
        rel_docs (Sequence[str]): Changed docs paths.
        rel_all (Sequence[str]): All changed paths.

    Returns:
        Optional[List[str]]: Command arguments or None if no targets.
    """
    exe = require_executable(
        'lychee',
        install_hint='Install lychee to enable external link checks.',
    )
    if not exe:
        return [
            sys.executable,
            '-c',
            "import sys; print('lychee is required for doc checks'); sys.exit(1)",
        ]
    targets = list(rel_docs) if rel_docs else list(rel_all) if rel_all else list(DOCS_SCOPE)
    if not targets:
        return None
    return [exe, '--config', LYCHEE_CONFIG, *targets]


def _build_mermaid_command(
    rel_docs: Sequence[str],
    *,
    mermaid_jobs: Optional[int],
    mermaid_cache: Optional[bool],
    mermaid_config: Optional[str],
) -> List[str]:
    """Build the mermaid render command.

    Args:
        rel_docs (Sequence[str]): Changed docs paths.
        mermaid_jobs (Optional[int]): Parallel job count for Mermaid.
        mermaid_cache (Optional[bool]): Whether to enable Mermaid cache.
        mermaid_config (Optional[str]): Optional Mermaid config path.

    Returns:
        List[str]: Command arguments.
    """
    command = build_module_command(MERMAID_RENDER, '--root', DOCS_DIRNAME)
    if mermaid_jobs is not None:
        command.extend(['--jobs', str(mermaid_jobs)])
    if mermaid_cache is not None:
        command.append('--cache' if mermaid_cache else '--no-cache')
    if mermaid_config is not None:
        command.extend(['--mermaid-config', mermaid_config])
    if rel_docs:
        command.extend(rel_docs)
    return command


def _build_ssot_steps(
    rel_ssot: Sequence[str],
    *,
    doc_jobs: Optional[int],
) -> List[Dict[str, List[str]]]:
    """Build full SSOT doc-check steps.

    Args:
        rel_ssot (Sequence[str]): Changed SSOT paths.
        doc_jobs (Optional[int]): Parallel job count.

    Returns:
        List[Dict[str, List[str]]]: Ordered SSOT check steps.
    """
    job_args = ['--jobs', str(doc_jobs)] if doc_jobs is not None else []
    suffix = list(rel_ssot) if rel_ssot else []
    return [
        _make_step(
            'Check SSOT doc format',
            build_module_command(DOC_FORMAT, *job_args, *suffix),
        ),
        _make_step(
            'Check SSOT metadata',
            build_module_command(SSOT_METADATA, *suffix),
        ),
        _make_step(
            'Check SSOT naming',
            build_module_command(DOC_NAMING, '--root', SSOT_ROOT, *suffix),
        ),
        _make_step(
            'Check SSOT registry',
            build_module_command(DOC_REGISTRY, *suffix),
        ),
        _make_step(
            'Check SSOT size',
            build_module_command(DOC_SIZE, *job_args, *suffix),
        ),
        _make_step(
            'Check SSOT anchors',
            build_module_command(DOC_ANCHORS, '--root', SSOT_ROOT, *suffix),
        ),
        _make_step(
            'Check CJK in SSOT docs',
            build_module_command(NO_CJK, *suffix),
        ),
    ]


def _build_ssot_fast_steps(
    rel_ssot: Sequence[str],
    *,
    doc_jobs: Optional[int],
) -> List[Dict[str, List[str]]]:
    """Build fast SSOT doc-check steps.

    Args:
        rel_ssot (Sequence[str]): Changed SSOT paths.
        doc_jobs (Optional[int]): Parallel job count.

    Returns:
        List[Dict[str, List[str]]]: Ordered SSOT check steps.
    """
    job_args = ['--jobs', str(doc_jobs)] if doc_jobs is not None else []
    suffix = list(rel_ssot) if rel_ssot else []
    return [
        _make_step(
            'SSOT doc format (warn-only)',
            build_module_command(DOC_FORMAT, '--warn-only', *job_args, *suffix),
        ),
        _make_step(
            'SSOT doc size (warn-only)',
            build_module_command(DOC_SIZE, '--warn-only', *job_args, *suffix),
        ),
    ]


def _build_linkcheck_command(output_dir: str) -> List[str]:
    """Build the Sphinx linkcheck command.

    Args:
        output_dir (str): Linkcheck output directory.

    Returns:
        List[str]: Command arguments.
    """
    return build_module_command(
        DOCS_LINKCHECK,
        '--builder',
        'linkcheck',
        '--output-dir',
        output_dir,
        '--no-ssot-counts',
    )

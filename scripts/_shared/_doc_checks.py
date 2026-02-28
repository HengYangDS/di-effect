"""Doc check command plan helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from scripts._shared._doc_utils import DOCS_DIRNAME
from scripts._shared._doc_utils import SSOT_DIRNAME
from scripts._shared._tooling import build_module_command
from scripts._shared._tooling import find_executable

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
DOC_MODULES = 'scripts.checks.check_doc_modules'
MARKDOWN_LINT = 'scripts.checks.check_markdown_lint'
DOC_FRESHNESS = 'scripts.checks.check_doc_freshness'
DOC_AUTO_BLOCKS = 'scripts.maintenance.update_doc_auto_blocks'

MARKDOWNLINT_CONFIG = '.config/lint/markdown/.markdownlint-cli2.yaml'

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
    return {'label': label, 'command': command}


def _build_markdown_steps(rel_all: Sequence[str]) -> List[Dict[str, List[str]]]:
    suffix = list(rel_all) if rel_all else []
    return [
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
            'Check doc auto blocks',
            build_module_command(DOC_AUTO_BLOCKS, '--check'),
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


def _build_mdformat_command(rel_all: Sequence[str]) -> List[str]:
    return build_module_command(
        'scripts.run.run_markdown_format',
        '--check',
        '--include-ssot',
        *list(rel_all),
    )


def _build_markdownlint_command(rel_all: Sequence[str]) -> List[str]:
    exe = find_executable('markdownlint-cli2')
    if exe and rel_all:
        return [exe, '--config', MARKDOWNLINT_CONFIG, *rel_all]
    return build_module_command(MARKDOWN_LINT, *list(rel_all))


def _build_doc_links_command(
    rel_docs: Sequence[str],
    *,
    doc_jobs: Optional[int],
    markdown_root: Optional[str],
) -> List[str]:
    command = build_module_command(DOC_LINKS)
    if doc_jobs is not None:
        command.extend(['--jobs', str(doc_jobs)])
    if rel_docs:
        command.extend(rel_docs)
        return command
    if markdown_root:
        command.extend(['--root', markdown_root])
    return command


def _build_mermaid_command(
    rel_docs: Sequence[str],
    *,
    mermaid_jobs: Optional[int],
    mermaid_cache: Optional[bool],
    mermaid_config: Optional[str],
) -> List[str]:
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
    return build_module_command(
        DOCS_LINKCHECK,
        '--builder',
        'linkcheck',
        '--output-dir',
        output_dir,
        '--no-ssot-counts',
    )

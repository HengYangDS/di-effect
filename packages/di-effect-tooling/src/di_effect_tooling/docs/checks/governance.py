"""Governance-surface planning helpers for documentation checks.

Responsibility: build repo-guidance, integrity, and SSOT command rows for docs checks.
Usage: imported from ``di_effect_tooling.docs.checks.planning`` and focused package tests.
Boundary: in-memory command planning only; no filesystem mutation or command execution.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence

from di_effect_tooling.docs.runtime.paths import DOCS_DIRNAME
from di_effect_tooling.repo.docs.governance.naming.defaults import DEFAULTS as DOC_NAMING_DEFAULTS
from di_effect_tooling.repo.runtime.commands.checks.control_plane.public import (
    build_control_plane_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import (
    build_docs_content_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import (
    build_docs_governance_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import (
    build_docs_quality_check_command,
)

from ._catalog import _ACTIVE_DOC_SPEC_LINKS
from ._catalog import _AGENT_BACKEND_CONTRACT_EXACT_PATHS
from ._catalog import _AGENT_BACKEND_CONTRACT_PREFIXES
from ._catalog import _AGENT_GUIDE_CONTRACT_EXACT_PATHS
from ._catalog import _AGENT_GUIDE_CONTRACT_PREFIXES
from ._catalog import _CONTENT_DOC_ANCHORS
from ._catalog import _CONTENT_DOC_FORMAT
from ._catalog import _DOC_CONTRACTS
from ._catalog import _DOC_NAMING
from ._catalog import _DOC_ORPHAN
from ._catalog import _DOC_PATH_GUIDANCE
from ._catalog import _DOC_PATH_GUIDANCE_EXACT_PATHS
from ._catalog import _DOC_PATH_GUIDANCE_PREFIXES
from ._catalog import _DOC_REGISTRY
from ._catalog import _DOC_STRUCTURE_BOUNDARIES
from ._catalog import _QUALITY_DOC_DEPTH
from ._catalog import _QUALITY_DOC_SIZE
from ._catalog import _QUALITY_DOC_UNIQUENESS
from ._catalog import _QUALITY_NO_CJK
from ._catalog import _QUALITY_SSOT_METADATA
from ._catalog import OptionalInt
from ._catalog import Step
from .scope import build_chunked_steps
from .scope import build_steps_for_scope
from .scope import make_step
from .scope import scope_touches_repo_guidance

# ============================================================================
# Public API
# ============================================================================


def build_docs_structure_boundary_steps() -> list[Step]:
    """Build repo-wide docs source-tree boundary steps."""
    return [
        make_step(
            'Check docs structure boundaries',
            build_docs_governance_check_command(_DOC_STRUCTURE_BOUNDARIES),
        )
    ]


def build_repo_doc_integrity_steps() -> list[Step]:
    """Build repo-wide doc integrity steps for full scans."""
    return [
        make_step(
            'Check doc depth',
            build_docs_quality_check_command(_QUALITY_DOC_DEPTH, '--root', DOCS_DIRNAME),
        ),
        make_step(
            'Check doc orphans',
            build_docs_governance_check_command(
                _DOC_ORPHAN,
                '--registry',
                f'{DOCS_DIRNAME}/_meta/registry.toml',
                '--zones',
                DOCS_DIRNAME,
            ),
        ),
    ]


def build_doc_scope_governance_steps(rel_docs: Sequence[str]) -> list[Step]:
    """Build doc-scope governance steps for active docs surfaces."""
    steps = build_chunked_steps(
        'Check active doc/spec links',
        rel_docs,
        lambda chunk: build_docs_governance_check_command(_ACTIVE_DOC_SPEC_LINKS, *chunk),
    )
    steps.extend(
        build_chunked_steps(
            'Check doc naming',
            rel_docs,
            lambda chunk: build_docs_governance_check_command(
                _DOC_NAMING,
                '--root',
                DOC_NAMING_DEFAULTS.governed_root,
                *chunk,
            ),
        )
    )
    return steps


def build_repo_guidance_steps(rel_all: Sequence[str]) -> list[Step]:
    """Build repo-wide guidance and contract steps for one Markdown scope."""
    steps = []
    if scope_touches_repo_guidance(
        rel_all,
        exact_paths=_DOC_PATH_GUIDANCE_EXACT_PATHS,
        prefixes=_DOC_PATH_GUIDANCE_PREFIXES,
    ):
        steps.extend(
            build_chunked_steps(
                'Check doc path guidance',
                rel_all,
                lambda chunk: build_docs_governance_check_command(_DOC_PATH_GUIDANCE, *chunk),
            )
        )
    if scope_touches_repo_guidance(
        rel_all,
        exact_paths=_AGENT_BACKEND_CONTRACT_EXACT_PATHS,
        prefixes=_AGENT_BACKEND_CONTRACT_PREFIXES,
    ):
        steps.append(
            make_step(
                'Check agent backend contract',
                build_control_plane_check_command('backend'),
            )
        )
    if scope_touches_repo_guidance(
        rel_all,
        exact_paths=_AGENT_GUIDE_CONTRACT_EXACT_PATHS,
        prefixes=_AGENT_GUIDE_CONTRACT_PREFIXES,
    ):
        steps.append(
            make_step(
                'Check agent guide contract',
                build_control_plane_check_command('guide'),
            )
        )
    return steps


def build_ssot_steps(rel_ssot: Sequence[str], *, doc_jobs: OptionalInt) -> list[Step]:
    """Build full SSOT doc-check steps."""
    job_args = ['--jobs', str(doc_jobs)] if doc_jobs is not None else []
    return build_steps_for_scope(
        rel_ssot,
        (
            (
                'Check SSOT doc format',
                lambda chunk: build_docs_content_check_command(
                    _CONTENT_DOC_FORMAT, *job_args, *chunk
                ),
            ),
            (
                'Check SSOT metadata',
                lambda chunk: build_docs_quality_check_command(_QUALITY_SSOT_METADATA, *chunk),
            ),
            (
                'Check SSOT registry',
                lambda chunk: build_docs_governance_check_command(_DOC_REGISTRY, *chunk),
            ),
            (
                'Check SSOT size',
                lambda chunk: build_docs_quality_check_command(
                    _QUALITY_DOC_SIZE, *job_args, *chunk
                ),
            ),
            (
                'Check SSOT anchors',
                lambda chunk: build_docs_content_check_command(
                    _CONTENT_DOC_ANCHORS,
                    '--root',
                    DOCS_DIRNAME,
                    *chunk,
                ),
            ),
            (
                'Check language boundaries in SSOT scope',
                lambda chunk: build_docs_quality_check_command(_QUALITY_NO_CJK, *chunk),
            ),
            (
                'Check DocOS contracts (warn-only)',
                lambda chunk: build_docs_governance_check_command(
                    _DOC_CONTRACTS,
                    '--root',
                    DOCS_DIRNAME,
                    '--warn-only',
                    *chunk,
                ),
            ),
            (
                'Check DocOS uniqueness (warn-only)',
                lambda chunk: build_docs_quality_check_command(
                    _QUALITY_DOC_UNIQUENESS,
                    '--root',
                    DOCS_DIRNAME,
                    '--warn-only',
                    *chunk,
                ),
            ),
        ),
    )


def build_ssot_fast_steps(rel_ssot: Sequence[str], *, doc_jobs: OptionalInt) -> list[Step]:
    """Build fast SSOT doc-check steps."""
    job_args = ['--jobs', str(doc_jobs)] if doc_jobs is not None else []
    return build_steps_for_scope(
        rel_ssot,
        (
            (
                'SSOT doc format (warn-only)',
                lambda chunk: build_docs_content_check_command(
                    _CONTENT_DOC_FORMAT,
                    '--warn-only',
                    *job_args,
                    *chunk,
                ),
            ),
            (
                'SSOT doc size (warn-only)',
                lambda chunk: build_docs_quality_check_command(
                    _QUALITY_DOC_SIZE,
                    '--warn-only',
                    *job_args,
                    *chunk,
                ),
            ),
        ),
    )

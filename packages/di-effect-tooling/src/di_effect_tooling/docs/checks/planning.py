"""Documentation-check planning runtime.

Responsibility: assemble the ordered command plan for full and fast docs-check flows.
Usage: import ``DocCheckPlanRequest`` and ``build_doc_check_steps`` from CLI wrappers and tests.
Boundary: in-memory planning only; no CLI parsing, filesystem mutation, or command execution.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.lint.gate_policy import DOC_CHECKS_LOCAL_ANCHORS_ENABLED
from di_effect_tooling.lint.gate_policy import DOC_CHECKS_LOCAL_ANCHORS_FILE_ONLY
from di_effect_tooling.lint.gate_policy import DOC_CHECKS_LOCAL_ANCHORS_INCLUDE_FRAGMENTS
from di_effect_tooling.process.commands.argv import build_module_command
from di_effect_tooling.repo.artifact_defaults import DOCS_ARTIFACTS

from ._catalog import _DOCS_LINKCHECK
from ._catalog import OptionalBool
from ._catalog import OptionalInt
from ._catalog import OptionalStr
from ._catalog import Step
from .content import build_doc_links_steps
from .content import build_lychee_steps
from .content import build_markdown_steps
from .content import build_mermaid_steps
from .governance import build_doc_scope_governance_steps
from .governance import build_repo_doc_integrity_steps
from .governance import build_repo_guidance_steps
from .governance import build_ssot_fast_steps
from .governance import build_ssot_steps
from .scope import make_step

# ============================================================================
# Definition Support
# ============================================================================


def _normalize_rel_paths(raw: object, *, field_name: str) -> Tuple[str, ...]:
    if raw is None:
        return ()
    if isinstance(raw, str) or not isinstance(raw, Sequence):
        raise TypeError(f'doc check request.{field_name} must be a sequence of strings')

    normalized: List[str] = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'doc check request.{field_name} entries must be strings')
        token = item.strip()
        if not token:
            raise ValueError(f'doc check request.{field_name} entries must be non-empty')
        normalized.append(token)
    return tuple(normalized)


def _optional_int(raw: object, *, field_name: str) -> Optional[int]:
    if raw is None:
        return None
    if isinstance(raw, bool) or not isinstance(raw, int):
        raise TypeError(f'doc check request.{field_name} must be int or None')
    return raw


def _optional_bool(raw: object, *, field_name: str) -> Optional[bool]:
    if raw is None:
        return None
    if not isinstance(raw, bool):
        raise TypeError(f'doc check request.{field_name} must be bool or None')
    return raw


def _require_bool(raw: object, *, field_name: str) -> bool:
    if not isinstance(raw, bool):
        raise TypeError(f'doc check request.{field_name} must be bool')
    return raw


def _optional_string(raw: object, *, field_name: str) -> Optional[str]:
    if raw is None:
        return None
    if not isinstance(raw, str):
        raise TypeError(f'doc check request.{field_name} must be str or None')
    token = raw.strip()
    return token or None


def _normalize_ssot_mode(raw: object) -> str:
    if not isinstance(raw, str):
        raise TypeError('doc check request.ssot_mode must be str')
    mode = raw.strip()
    if mode not in {'fast', 'full'}:
        raise ValueError('doc check request.ssot_mode must be "fast" or "full"')
    return mode


# ============================================================================
# Public API
# ============================================================================


@frozen
class DocCheckPlanRequest:
    """Canonical request carrier for one doc-check planning pass."""

    rel_all: Tuple[str, ...] = field(
        converter=lambda raw: _normalize_rel_paths(raw, field_name='rel_all')
    )
    rel_docs: Tuple[str, ...] = field(
        converter=lambda raw: _normalize_rel_paths(raw, field_name='rel_docs')
    )
    rel_ssot: Tuple[str, ...] = field(
        converter=lambda raw: _normalize_rel_paths(raw, field_name='rel_ssot')
    )
    doc_jobs: OptionalInt = field(
        default=None,
        converter=lambda raw: _optional_int(raw, field_name='doc_jobs'),
    )
    mermaid_jobs: OptionalInt = field(
        default=None,
        converter=lambda raw: _optional_int(raw, field_name='mermaid_jobs'),
    )
    mermaid_cache: OptionalBool = field(
        default=None,
        converter=lambda raw: _optional_bool(raw, field_name='mermaid_cache'),
    )
    mermaid_config: OptionalStr = field(
        default=None,
        converter=lambda raw: _optional_string(raw, field_name='mermaid_config'),
    )
    markdown_root: OptionalStr = field(
        default=None,
        converter=lambda raw: _optional_string(raw, field_name='markdown_root'),
    )
    docs_linkcheck_output: OptionalStr = field(
        default=None,
        converter=lambda raw: _optional_string(raw, field_name='docs_linkcheck_output'),
    )
    include_ssot: bool = field(
        default=False,
        converter=lambda raw: _require_bool(raw, field_name='include_ssot'),
    )
    include_linkcheck: bool = field(
        default=False,
        converter=lambda raw: _require_bool(raw, field_name='include_linkcheck'),
    )
    path_limited: bool = field(
        default=False,
        converter=lambda raw: _require_bool(raw, field_name='path_limited'),
    )
    ssot_mode: str = field(default='full', converter=_normalize_ssot_mode)


def build_doc_check_steps(
    request: Optional[DocCheckPlanRequest] = None,
    **request_kwargs: object,
) -> List[Step]:
    """Build the ordered doc-check command plan."""
    resolved_request = _resolve_request(request, request_kwargs)
    steps = build_markdown_steps(resolved_request.rel_all)

    if not resolved_request.path_limited or resolved_request.rel_docs or resolved_request.rel_all:
        steps.extend(
            build_mermaid_steps(
                rel_docs=resolved_request.rel_docs,
                rel_all=resolved_request.rel_all,
                mermaid_jobs=resolved_request.mermaid_jobs,
                mermaid_cache=resolved_request.mermaid_cache,
                mermaid_config=resolved_request.mermaid_config,
                path_limited=resolved_request.path_limited,
            )
        )
    if not resolved_request.path_limited or resolved_request.rel_docs:
        steps.extend(
            build_doc_links_steps(
                rel_docs=resolved_request.rel_docs,
                doc_jobs=resolved_request.doc_jobs,
                markdown_root=resolved_request.markdown_root,
            )
        )
        if not resolved_request.path_limited:
            steps.extend(build_repo_doc_integrity_steps())
        steps.extend(build_doc_scope_governance_steps(resolved_request.rel_docs))
    steps.extend(build_repo_guidance_steps(resolved_request.rel_all))

    if resolved_request.include_ssot and (
        not resolved_request.path_limited or resolved_request.rel_ssot
    ):
        builder = (
            build_ssot_fast_steps if resolved_request.ssot_mode == 'fast' else build_ssot_steps
        )
        steps.extend(
            builder(
                resolved_request.rel_ssot,
                doc_jobs=resolved_request.doc_jobs,
            )
        )

    steps.extend(
        build_lychee_steps(
            label='Check external links (lychee)',
            rel_docs=resolved_request.rel_docs,
            rel_all=resolved_request.rel_all,
        )
    )
    if DOC_CHECKS_LOCAL_ANCHORS_ENABLED:
        steps.extend(
            build_lychee_steps(
                label='Check local anchors (lychee)',
                rel_docs=resolved_request.rel_docs,
                rel_all=resolved_request.rel_all,
                include_fragments=DOC_CHECKS_LOCAL_ANCHORS_INCLUDE_FRAGMENTS,
                file_only=DOC_CHECKS_LOCAL_ANCHORS_FILE_ONLY,
            )
        )

    if resolved_request.include_linkcheck:
        steps.append(
            make_step(
                'Sphinx linkcheck',
                _build_linkcheck_command(
                    resolved_request.docs_linkcheck_output or DOCS_ARTIFACTS.linkcheck_dir
                ),
            )
        )
    return steps


# ============================================================================
# Private Helpers
# ============================================================================


def _build_linkcheck_command(output_dir: str) -> List[str]:
    return build_module_command(
        _DOCS_LINKCHECK,
        '--builder',
        'linkcheck',
        '--output-dir',
        output_dir,
        '--no-ssot-counts',
    )


def _resolve_request(
    request: Optional[DocCheckPlanRequest],
    request_kwargs: Dict[str, object],
) -> DocCheckPlanRequest:
    if request is None:
        return DocCheckPlanRequest(**request_kwargs)
    if request_kwargs:
        raise TypeError('build_doc_check_steps accepts either request or keyword fields, not both')
    return request

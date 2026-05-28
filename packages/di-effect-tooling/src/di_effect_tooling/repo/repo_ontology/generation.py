"""Repo ontology generation runtime.

Responsibility: Assemble RepoOS compiled-view payloads and manage canonical artifacts.
Usage: Import from package-owned CLI entrypoints or focused runtime tests.
Boundary: Read repo ontology inputs and write derived artifacts; no script bootstrap.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_stdlib.runtime.time import utc_now
from di_effect_tooling.docs.runtime.mdformat import format_markdown
from di_effect_tooling.docs.runtime.mdformat import resolve_mdformat_config_dir
from di_effect_tooling.repo.repo_ontology.loading import load_repo_ontology_strict
from di_effect_tooling.repo.repo_ontology.model.constants import REPO_ONTOLOGY_OUTPUT_JSON_PATH
from di_effect_tooling.repo.repo_ontology.model.constants import REPO_ONTOLOGY_SUMMARY_MD_PATH
from di_effect_tooling.repo.repo_ontology.rules_projection import RULES_ROOT_PATH
from di_effect_tooling.repo.repo_ontology.rules_projection import (
    build_rules_root_surface_coverage_document,
)
from di_effect_tooling.repo.repo_ontology.view import compile_repo_ontology_view
from di_effect_tooling.repo.repo_ontology.view import render_repo_ontology_summary
from di_effect_tooling.repo.runtime.artifacts.normalization import normalize_nonblank_artifact_text
from di_effect_tooling.repo.runtime.artifacts.sync import ArtifactCheckReport
from di_effect_tooling.repo.runtime.artifacts.sync import ArtifactProjection
from di_effect_tooling.repo.runtime.artifacts.sync import check_artifact_projections
from di_effect_tooling.repo.runtime.artifacts.sync import json_document_artifact_projection
from di_effect_tooling.repo.runtime.artifacts.sync import text_artifact_projection
from di_effect_tooling.repo.runtime.artifacts.sync import write_artifact_projections

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_OUTPUT_JSON = REPO_ONTOLOGY_OUTPUT_JSON_PATH
DEFAULT_OUTPUT_MD = REPO_ONTOLOGY_SUMMARY_MD_PATH
_GENERATOR_ID = 'di_effect_tooling.repo.repo_ontology.generation'

# ============================================================================
# Public API
# ============================================================================


def build_repo_ontology_payload(root: Path) -> dict[str, object]:
    """Build one compiled RepoOS payload."""
    ontology = load_repo_ontology_strict(root)
    payload = compile_repo_ontology_view(ontology)
    payload['generated_at_utc'] = utc_now()
    payload['generator'] = _GENERATOR_ID
    return payload


def build_repo_ontology_markdown(
    payload: dict[str, object],
    *,
    root: Path,
    output_md: Path,
) -> str:
    """Render and format one markdown summary from the compiled payload."""
    path = output_md if output_md.is_absolute() else (root / output_md)
    markdown = render_repo_ontology_summary(payload)
    return _format_markdown_with_runtime_fallback(path, markdown, root=root)


def write_repo_ontology_artifacts(
    *,
    payload: dict[str, object],
    markdown: str,
    output_json: Path,
    output_md: Path,
    root: Path,
) -> None:
    """Write RepoOS artifacts."""
    write_artifact_projections(
        _repo_ontology_artifact_projections(
            payload=payload,
            markdown=markdown,
            output_json=output_json,
            output_md=output_md,
            root=root,
        )
    )


def check_repo_ontology_artifacts(
    *,
    payload: dict[str, object],
    markdown: str,
    output_json: Path,
    output_md: Path,
    root: Path,
) -> int:
    """Check RepoOS artifacts without writing changes."""
    return check_artifact_projections(
        _repo_ontology_check_projections(
            payload=payload,
            markdown=markdown,
            output_json=output_json,
            output_md=output_md,
            root=root,
        ),
        report=ArtifactCheckReport(
            success_message='RepoOS ontology artifacts are up to date.',
            failure_header='RepoOS ontology artifacts are out of date:',
            failure_message='- {path}',
        ),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _repo_ontology_check_projections(
    *,
    payload: dict[str, object],
    markdown: str,
    output_json: Path,
    output_md: Path,
    root: Path,
) -> tuple[ArtifactProjection, ...]:
    projections = _repo_ontology_artifact_projections(
        payload=payload,
        markdown=markdown,
        output_json=output_json,
        output_md=output_md,
        root=root,
    )
    default_runtime_json = root / REPO_ONTOLOGY_OUTPUT_JSON_PATH
    return tuple(
        projection for projection in projections if projection.path != default_runtime_json
    )


def _repo_ontology_artifact_projections(
    *,
    payload: dict[str, object],
    markdown: str,
    output_json: Path,
    output_md: Path,
    root: Path,
) -> tuple[ArtifactProjection, ...]:
    projections: list[ArtifactProjection] = [
        json_document_artifact_projection(
            root,
            output_json,
            payload,
            indent=2,
            sort_keys=True,
            compare_ignored_keys=('generated_at_utc',),
        ),
        text_artifact_projection(
            root,
            output_md,
            markdown,
            normalize=normalize_nonblank_artifact_text,
        ),
    ]
    rules_root_markdown = build_rules_root_surface_coverage_document(root)
    if rules_root_markdown is not None:
        rules_root_markdown = _format_markdown_with_runtime_fallback(
            root / RULES_ROOT_PATH,
            rules_root_markdown,
            root=root,
        )
        projections.append(
            text_artifact_projection(
                root,
                RULES_ROOT_PATH,
                rules_root_markdown,
                normalize=normalize_nonblank_artifact_text,
            )
        )
    return tuple(projections)


def _format_markdown_with_runtime_fallback(path: Path, markdown: str, *, root: Path) -> str:
    try:
        return format_markdown(
            path,
            markdown,
            config_dir=resolve_mdformat_config_dir(root),
        )
    except RuntimeError as exc:
        if not _is_mdformat_runtime_unavailable(exc):
            raise
        return markdown if markdown.endswith('\n') else markdown + '\n'


def _is_mdformat_runtime_unavailable(exc: RuntimeError) -> bool:
    return str(exc).startswith('mdformat runtime is unavailable in the current interpreter ')

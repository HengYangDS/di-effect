"""Quality-tool inventory artifact runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_core.runtime.fingerprints.content import digest_tokens
from di_effect_core.runtime.fingerprints.filesystem import file_content_digest
from di_effect_core.runtime.fingerprints.filesystem import path_stat_token
from di_effect_stdlib.runtime.time import utc_now
from di_effect_tooling.docs.runtime.mdformat import format_markdown
from di_effect_tooling.docs.runtime.mdformat import resolve_mdformat_config_dir
from di_effect_tooling.git.commands.files import git_ls_files
from di_effect_tooling.lint.gate_policy import QUALITY_INVENTORY_OUTPUT_JSON
from di_effect_tooling.lint.gate_policy import QUALITY_INVENTORY_OUTPUT_MD
from di_effect_tooling.repo.quality_tool_inventory.policy.principles import (
    collect_principle_backend_inventory,
)
from di_effect_tooling.repo.quality_tool_inventory.rendering.markdown import (
    render_quality_tool_inventory_markdown,
)
from di_effect_tooling.repo.quality_tool_inventory.runtime.surface_coverage import (
    collect_surface_inventory,
)
from di_effect_tooling.repo.quality_tool_inventory.sources.inventory import (
    collect_external_quality_tool_inventory,
)
from di_effect_tooling.repo.quality_tool_inventory.sources.inventory import (
    collect_justfile_inventory,
)
from di_effect_tooling.repo.quality_tool_inventory.sources.inventory import collect_policy_inventory
from di_effect_tooling.repo.quality_tool_inventory.sources.inventory import (
    collect_pre_commit_inventory,
)
from di_effect_tooling.repo.quality_tool_inventory.sources.lint_configs import (
    collect_lint_config_inventory,
)
from di_effect_tooling.repo.quality_tool_inventory.sources.tool_stacks import (
    collect_tool_stack_inventory,
)
from di_effect_tooling.repo.quality_tool_inventory.summary_metrics import (
    QUALITY_TOOL_INVENTORY_SUMMARY_METRICS,
)
from di_effect_tooling.repo.quality_tool_inventory.text import object_dict
from di_effect_tooling.repo.runtime.artifacts.normalization import normalize_stripped_artifact_text
from di_effect_tooling.repo.runtime.artifacts.sync import ArtifactCheckReport
from di_effect_tooling.repo.runtime.artifacts.sync import ArtifactProjection
from di_effect_tooling.repo.runtime.artifacts.sync import check_artifact_projections
from di_effect_tooling.repo.runtime.artifacts.sync import json_document_artifact_projection
from di_effect_tooling.repo.runtime.artifacts.sync import resolve_artifact_path
from di_effect_tooling.repo.runtime.artifacts.sync import text_artifact_projection
from di_effect_tooling.repo.runtime.artifacts.sync import write_artifact_projections
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_output
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.tool_stack.catalog import TOOL_STACK_REGISTRY
from di_effect_tooling.repo.tool_stack.runtime_surface import TOOL_STACK_LAUNCHER_KINDS
from di_effect_tooling.repo.tool_stack.runtime_surface import tool_stack_runtime_surface
from di_effect_tooling.runtime.shape import float_value
from di_effect_tooling.runtime.shape import int_value

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_OUTPUT_JSON = Path(QUALITY_INVENTORY_OUTPUT_JSON)
DEFAULT_OUTPUT_MD = Path(QUALITY_INVENTORY_OUTPUT_MD)
CACHE_ENV = 'DI_EFFECT_QUALITY_TOOL_INVENTORY_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_QUALITY_TOOL_INVENTORY_CACHE_PATH'
CACHE_VERSION = 1
CACHE_KEY = 'quality-tool-inventory'
DEFAULT_CACHE_PATH = Path('var/cache/repo/quality_tool_inventory.json')
_DEPRECATED_ARTIFACT_PATHS = (
    Path('docs/_generated/quality_tooling_inventory.host.md'),
    Path('docs/_generated/quality_tooling_inventory.json'),
)
_PLACEHOLDER_PATHS = (Path('docs/_static/.gitkeep'), Path('docs/_templates/.gitkeep'))
_RESERVED_ARTIFACT_PATHS = (*_DEPRECATED_ARTIFACT_PATHS, *_PLACEHOLDER_PATHS)
_RESERVED_ARTIFACT_TOKENS = frozenset(path.as_posix() for path in _RESERVED_ARTIFACT_PATHS)
_ROOT_COMPONENT_BUILDERS = (
    ('policy', 'collect_policy_inventory', collect_policy_inventory),
    ('pre_commit', 'collect_pre_commit_inventory', collect_pre_commit_inventory),
    ('justfile', 'collect_justfile_inventory', collect_justfile_inventory),
    ('lint_configs', 'collect_lint_config_inventory', collect_lint_config_inventory),
    (
        'external_quality_tools',
        'collect_external_quality_tool_inventory',
        collect_external_quality_tool_inventory,
    ),
)

# ============================================================================
# Public API
# ============================================================================


def build_quality_tool_inventory_payload(root: Path) -> Dict[str, object]:
    """Build one quality-tool inventory payload."""
    components = _build_quality_tool_inventory_components(root)
    return {
        'generated_at_utc': utc_now(),
        'summary': _build_quality_tool_inventory_summary(components),
        **components,
    }


def build_quality_tool_inventory_markdown(
    payload: Dict[str, object],
    *,
    root: Path,
    output_md: Path,
) -> str:
    """Render and format one quality-tool inventory Markdown artifact."""
    path = resolve_artifact_path(root, output_md)
    markdown = render_quality_tool_inventory_markdown(payload)
    try:
        return format_markdown(path, markdown, config_dir=resolve_mdformat_config_dir(root))
    except RuntimeError as exc:
        if not str(exc).startswith('mdformat runtime is unavailable in the current interpreter '):
            raise
        return markdown if markdown.endswith('\n') else markdown + '\n'


def collect_quality_tool_inventory_side_artifact_issues(root: Path) -> List[str]:
    """Return deprecated-artifact and placeholder drift issues."""
    issues = [
        f'deprecated_artifact_present:{rel.as_posix()}'
        for rel in _DEPRECATED_ARTIFACT_PATHS
        if (root / rel).exists()
    ]
    issues.extend(
        (
            f'missing_placeholder:{rel.as_posix()}'
            if not path.exists()
            else f'placeholder_not_empty:{rel.as_posix()}'
        )
        for rel in _PLACEHOLDER_PATHS
        for path in (root / rel,)
        if not path.exists() or path.stat().st_size > 0
    )
    return issues


def collect_reserved_output_target_issues(
    *,
    output_json: Path,
    output_md: Path,
    root: Path,
) -> List[str]:
    """Reject output targets that overlap reserved compatibility artifacts."""
    issues: List[str] = []
    for label, candidate in (('output_json', output_json), ('output_md', output_md)):
        try:
            rel = resolve_artifact_path(root, candidate).relative_to(root).as_posix()
        except ValueError:
            continue
        if rel in _RESERVED_ARTIFACT_TOKENS:
            issues.append(f'reserved_output_target:{label}:{rel}')
    return issues


def compute_quality_tool_inventory_fingerprint(root: Path) -> Optional[str]:
    """Return a conservative fingerprint for quality-tool inventory inputs."""
    paths = git_ls_files(root, ['*'], include_untracked=True, suffixes=None)
    if paths is None:
        return None
    tokens = []
    for path in _filter_quality_tool_inventory_input_paths(root, paths):
        token = path_stat_token(path)
        if token is None:
            return None
        tokens.append(token)
    return digest_tokens(tokens)


def compute_quality_tool_inventory_output_fingerprints(
    root: Path,
    *,
    output_json: Path = DEFAULT_OUTPUT_JSON,
    output_md: Path = DEFAULT_OUTPUT_MD,
) -> Optional[Dict[str, str]]:
    """Return content fingerprints for quality-tool inventory outputs."""
    fingerprints: Dict[str, str] = {}
    for output in (output_json, output_md):
        path = resolve_artifact_path(root, output)
        digest = file_content_digest(path)
        if digest is None:
            return None
        fingerprints[path.resolve().as_posix()] = digest
    return fingerprints


def check_quality_tool_inventory_artifacts(
    *,
    payload: Dict[str, object],
    markdown: str,
    output_json: Path,
    output_md: Path,
    root: Optional[Path] = None,
) -> int:
    """Check artifact drift without writing changes."""
    active_root = repo_root() if root is None else root
    side_issues = collect_quality_tool_inventory_side_artifact_issues(active_root)
    return check_artifact_projections(
        _quality_tool_inventory_artifact_projections(
            active_root,
            payload=payload,
            markdown=markdown,
            output_json=output_json,
            output_md=output_md,
        ),
        report=ArtifactCheckReport(
            success_message='Quality tooling inventory artifacts are up to date.',
            failure_header='Quality tooling inventory artifacts are out of date:',
            failure_message='- {path}',
        ),
        extra_failures=side_issues,
    )


def write_quality_tool_inventory_artifacts(
    *,
    payload: Dict[str, object],
    markdown: str,
    output_json: Path,
    output_md: Path,
    root: Optional[Path] = None,
) -> None:
    """Write one canonical pair of quality-tool inventory artifacts."""
    active_root = repo_root() if root is None else root
    write_artifact_projections(
        _quality_tool_inventory_artifact_projections(
            active_root,
            payload=payload,
            markdown=markdown,
            output_json=output_json,
            output_md=output_md,
        )
    )
    _normalize_side_artifacts(active_root)


# ============================================================================
# Private Helpers
# ============================================================================


def _build_quality_tool_inventory_components(root: Path) -> Dict[str, object]:
    components = {
        name: globals().get(builder_name, builder)(root)
        for name, builder_name, builder in _ROOT_COMPONENT_BUILDERS
    }
    components['tool_stacks'] = collect_tool_stack_inventory(
        tool_stack_registry=TOOL_STACK_REGISTRY,
        launcher_kinds=TOOL_STACK_LAUNCHER_KINDS,
        runtime_surface_fn=tool_stack_runtime_surface,
    )
    components['surface_coverage'] = collect_surface_inventory(
        root,
        policy_inventory=components['policy'],
        pre_commit_inventory=components['pre_commit'],
        justfile_inventory=components['justfile'],
    )
    components['principle_tool_backends'] = collect_principle_backend_inventory(
        root,
        policy_inventory=components['policy'],
        pre_commit_inventory=components['pre_commit'],
        justfile_inventory=components['justfile'],
        external_quality_tool_inventory=components['external_quality_tools'],
    )
    return components


def _build_quality_tool_inventory_summary(components: Dict[str, object]) -> Dict[str, object]:
    principle_summary = object_dict(
        object_dict(components.get('principle_tool_backends')).get('summary')
    )
    return {
        target: _summary_metric_value(
            principle_summary
            if source == 'principle_summary'
            else object_dict(components.get(source)),
            path=tuple(path.split('.')),
            kind=kind,
        )
        for _, target, source, path, kind in QUALITY_TOOL_INVENTORY_SUMMARY_METRICS
    }


def _summary_metric_value(payload: object, *, path: Tuple[str, ...], kind: str) -> object:
    value: object = payload
    for key in path:
        value = object_dict(value).get(key, 0) if isinstance(value, dict) else 0
    if kind == 'pct':
        return float_value(value or 0.0)
    if kind == 'len':
        return len(value) if isinstance(value, (list, tuple, set, dict)) else 0
    return int_value(value, default=0)


def _filter_quality_tool_inventory_input_paths(
    root: Path,
    paths: Iterable[Path],
) -> Sequence[Path]:
    output_tokens = {
        resolve_artifact_path(root, DEFAULT_OUTPUT_JSON).resolve().as_posix(),
        resolve_artifact_path(root, DEFAULT_OUTPUT_MD).resolve().as_posix(),
        (root / DEFAULT_CACHE_PATH).resolve().as_posix(),
    }
    out = []
    seen = set()
    for path in paths:
        try:
            resolved = path.resolve()
            rel = resolved.relative_to(root.resolve()).as_posix()
        except (OSError, ValueError):
            continue
        if rel.startswith('var/'):
            continue
        key = resolved.as_posix()
        if key in output_tokens or key in seen:
            continue
        seen.add(key)
        out.append(resolved)
    return tuple(sorted(out))


def _quality_tool_inventory_artifact_projections(
    root: Path,
    *,
    payload: Dict[str, object],
    markdown: str,
    output_json: Path,
    output_md: Path,
) -> Tuple[ArtifactProjection, ArtifactProjection]:
    return (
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
            normalize=normalize_stripped_artifact_text,
        ),
    )


def _normalize_side_artifacts(root: Path) -> None:
    for rel in _DEPRECATED_ARTIFACT_PATHS:
        path = root / rel
        if path.exists():
            path.unlink()
    for rel in _PLACEHOLDER_PATHS:
        write_text_output(root, rel, '', encoding='utf-8')

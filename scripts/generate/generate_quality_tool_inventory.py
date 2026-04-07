# ruff: noqa: E402, I001

"""Generate quality tooling inventory artifacts.

Responsibility: Build a comprehensive quality-tool inventory from live repo entrypoints.
Usage: Generate/update JSON and Markdown inventory artifacts; supports --check drift mode.
Boundary: Read repository metadata and command plans; does not execute quality gates.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

_SCRIPT_BOOTSTRAP_ROOT = Path(__file__).resolve().parents[2]
_SCRIPT_BOOTSTRAP_ROOT_VALUE = str(_SCRIPT_BOOTSTRAP_ROOT)
if _SCRIPT_BOOTSTRAP_ROOT_VALUE not in sys.path:
    sys.path.insert(0, _SCRIPT_BOOTSTRAP_ROOT_VALUE)
import scripts  # noqa: F401

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_stdlib.logging.formatting import utc_now
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.mdformat import format_markdown
from di_effect_tooling.docs.mdformat import resolve_mdformat_config_dir
from di_effect_tooling.lint.gate_policy import QUALITY_INVENTORY_OUTPUT_JSON
from di_effect_tooling.lint.gate_policy import QUALITY_INVENTORY_OUTPUT_MD
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.governance_kernel.registry import load_governance_principles
from di_effect_tooling.repo.governance_kernel.support import load_governance_kernel_exceptions
from di_effect_tooling.repo.governance_kernel.support import load_governance_kernel_profile
from di_effect_tooling.repo.quality_tool_inventory.common import (
    normalize_command_tokens,  # noqa: F401
)
from di_effect_tooling.repo.quality_tool_inventory.common import (
    normalize_script_token,  # noqa: F401
)
from di_effect_tooling.repo.quality_tool_inventory.common import safe_string  # noqa: F401
from di_effect_tooling.repo.quality_tool_inventory.common import string_list  # noqa: F401
from di_effect_tooling.repo.quality_tool_inventory.lint_configs import collect_lint_config_inventory
from di_effect_tooling.repo.quality_tool_inventory.markdown import (
    render_quality_tool_inventory_markdown as render_markdown,
)
from di_effect_tooling.repo.quality_tool_inventory.principles import (
    _collect_principle_backend_inventory as _collect_principle_backend_inventory_impl,
)
from di_effect_tooling.repo.quality_tool_inventory.script_coverage import collect_script_inventory
from di_effect_tooling.repo.quality_tool_inventory.sources import (
    _collect_external_quality_tool_inventory,
)
from di_effect_tooling.repo.quality_tool_inventory.sources import _collect_justfile_inventory
from di_effect_tooling.repo.quality_tool_inventory.sources import _collect_policy_inventory
from di_effect_tooling.repo.quality_tool_inventory.sources import _collect_pre_commit_inventory
from di_effect_tooling.repo.quality_tool_inventory.tool_stacks import collect_tool_stack_inventory
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.tool_stack.registry import TOOL_STACK_REGISTRY
from di_effect_tooling.repo.tool_stack.runtime_surface import TOOL_STACK_LAUNCHER_KINDS
from di_effect_tooling.repo.tool_stack.runtime_surface import tool_stack_runtime_surface

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

_DEFAULT_OUTPUT_JSON = Path(QUALITY_INVENTORY_OUTPUT_JSON)
_DEFAULT_OUTPUT_MD = Path(QUALITY_INVENTORY_OUTPUT_MD)
_DEPRECATED_ARTIFACT_PATHS = (
    Path('docs/_generated/quality_tooling_inventory.host.md'),
    Path('docs/_generated/quality_tooling_inventory.json'),
)
_PLACEHOLDER_PATHS = (
    Path('docs/_static/.gitkeep'),
    Path('docs/_templates/.gitkeep'),
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Generate quality tooling inventory artifacts.', add_completion=False)

OUTPUT_OPTION = typer.Option(
    _DEFAULT_OUTPUT_JSON,
    '--output',
    help='Output JSON artifact path.',
)
OUTPUT_MD_OPTION = typer.Option(
    _DEFAULT_OUTPUT_MD,
    '--output-md',
    help='Output Markdown artifact path.',
)
CHECK_OPTION = typer.Option(
    False,
    '--check',
    help='Check that inventory artifacts are up to date.',
)


@app.command()
def run(
    ctx: typer.Context,
    output: Path = OUTPUT_OPTION,
    output_md: Path = OUTPUT_MD_OPTION,
    check: bool = CHECK_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Generate quality tooling inventory JSON/Markdown artifacts."""
    args = SimpleNamespace(output=output, output_md=output_md, check=check)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _collect_principle_backend_inventory(
    root: Path,
    *,
    policy_inventory: Dict[str, object],
    pre_commit_inventory: Dict[str, object],
    justfile_inventory: Dict[str, object],
    external_quality_tool_inventory: Dict[str, object],
) -> Dict[str, object]:
    """Collect deep evidence for principle-declared tool backends."""
    return _collect_principle_backend_inventory_impl(
        root,
        policy_inventory=policy_inventory,
        pre_commit_inventory=pre_commit_inventory,
        justfile_inventory=justfile_inventory,
        external_quality_tool_inventory=external_quality_tool_inventory,
        load_governance_kernel_profile_fn=load_governance_kernel_profile,
        load_governance_principles_fn=load_governance_principles,
        load_governance_kernel_exceptions_fn=load_governance_kernel_exceptions,
    )


def _collect_script_inventory(
    root: Path,
    *,
    policy_inventory: Dict[str, object],
    pre_commit_inventory: Dict[str, object],
    justfile_inventory: Dict[str, object],
) -> Dict[str, object]:
    """Collect script coverage inventory via the canonical repo helper."""
    return collect_script_inventory(
        root,
        policy_inventory=policy_inventory,
        pre_commit_inventory=pre_commit_inventory,
        justfile_inventory=justfile_inventory,
        load_governance_kernel_profile_fn=load_governance_kernel_profile,
    )


def _build_payload(root: Path) -> Dict[str, object]:
    """Build quality tooling inventory payload."""
    policy_inventory = _collect_policy_inventory(root)
    pre_commit_inventory = _collect_pre_commit_inventory(root)
    justfile_inventory = _collect_justfile_inventory(root)
    lint_config_inventory = collect_lint_config_inventory(root)
    external_quality_tool_inventory = _collect_external_quality_tool_inventory(root)
    tool_stack_inventory = collect_tool_stack_inventory(
        tool_stack_registry=TOOL_STACK_REGISTRY,
        launcher_kinds=TOOL_STACK_LAUNCHER_KINDS,
        runtime_surface_fn=tool_stack_runtime_surface,
    )
    script_inventory = _collect_script_inventory(
        root,
        policy_inventory=policy_inventory,
        pre_commit_inventory=pre_commit_inventory,
        justfile_inventory=justfile_inventory,
    )
    principle_backend_inventory = _collect_principle_backend_inventory(
        root,
        policy_inventory=policy_inventory,
        pre_commit_inventory=pre_commit_inventory,
        justfile_inventory=justfile_inventory,
        external_quality_tool_inventory=external_quality_tool_inventory,
    )
    principle_backend_summary = (
        principle_backend_inventory.get('summary')
        if isinstance(principle_backend_inventory.get('summary'), dict)
        else {}
    )
    summary = {
        'policy_step_count': int(policy_inventory.get('step_count', 0)),
        'policy_tool_count': int(policy_inventory.get('tool_count', 0)),
        'pre_commit_hook_count': int(pre_commit_inventory.get('hook_count', 0)),
        'pre_commit_tool_count': int(pre_commit_inventory.get('tool_count', 0)),
        'just_recipe_count': int(justfile_inventory.get('recipe_count', 0)),
        'just_command_count': int(justfile_inventory.get('command_count', 0)),
        'lint_config_file_count': int(lint_config_inventory.get('file_count', 0)),
        'external_quality_tool_count': int(external_quality_tool_inventory.get('tool_count', 0)),
        'targeted_external_quality_tool_count': int(
            external_quality_tool_inventory.get('targeted_tool_count', 0)
        ),
        'external_quality_tool_target_count': int(
            external_quality_tool_inventory.get('target_count', 0)
        ),
        'runtime_probe_external_quality_tool_count': int(
            external_quality_tool_inventory.get('runtime_probe_count', 0)
        ),
        'tool_stack_count': int(tool_stack_inventory.get('stack_count', 0)),
        'primary_tool_stack_count': int(
            dict(tool_stack_inventory.get('tier_counts', {})).get('primary', 0)
        ),
        'exploratory_tool_stack_count': int(
            dict(tool_stack_inventory.get('tier_counts', {})).get('exploratory', 0)
        ),
        'default_enabled_tool_stack_count': int(
            tool_stack_inventory.get('default_enabled_count', 0)
        ),
        'launchable_tool_stack_count': int(tool_stack_inventory.get('launchable_count', 0)),
        'launcher_coverage_pct': float(tool_stack_inventory.get('launcher_coverage_pct', 0.0)),
        'compose_launcher_tool_stack_count': int(
            tool_stack_inventory.get('compose_launcher_count', 0)
        ),
        'delegated_launcher_tool_stack_count': int(
            tool_stack_inventory.get('delegated_launcher_count', 0)
        ),
        'multi_variant_tool_stack_count': int(tool_stack_inventory.get('multi_variant_count', 0)),
        'profiled_launcher_tool_stack_count': int(
            tool_stack_inventory.get('profiled_launcher_count', 0)
        ),
        'curated_action_tool_stack_count': int(tool_stack_inventory.get('curated_action_count', 0)),
        'readme_only_tool_stack_count': int(
            dict(tool_stack_inventory.get('launcher_counts', {})).get('readme-only', 0)
        ),
        'default_proof_tool_stack_count': int(
            dict(tool_stack_inventory.get('proof_lane_counts', {})).get('default', 0)
        ),
        'check_script_count': int(script_inventory.get('check_script_count', 0)),
        'run_script_count': int(script_inventory.get('run_script_count', 0)),
        'direct_referenced_script_count': int(
            script_inventory.get('direct_referenced_script_count', 0)
        ),
        'covered_script_count': int(script_inventory.get('covered_script_count', 0)),
        'uncovered_check_script_count': len(script_inventory.get('uncovered_check_scripts', [])),
        'uncovered_run_script_count': len(script_inventory.get('uncovered_run_scripts', [])),
        'principle_count': int(principle_backend_summary.get('principle_count', 0)),
        'principle_backend_count': int(principle_backend_summary.get('declared_backend_count', 0)),
        'active_principle_backend_count': int(
            principle_backend_summary.get('active_backend_count', 0)
        ),
        'adapted_principle_backend_count': int(
            principle_backend_summary.get('adapted_backend_count', 0)
        ),
        'excepted_principle_backend_count': int(
            principle_backend_summary.get('excepted_backend_count', 0)
        ),
        'missing_principle_backend_count': int(
            principle_backend_summary.get('missing_backend_count', 0)
        ),
        'principle_backend_coverage_pct': float(
            principle_backend_summary.get('backend_coverage_pct', 0.0)
        ),
        'fully_covered_principle_count': int(
            principle_backend_summary.get('fully_covered_principle_count', 0)
        ),
        'excepted_principle_count': int(
            principle_backend_summary.get('excepted_principle_count', 0)
        ),
        'partially_covered_principle_count': int(
            principle_backend_summary.get('partially_covered_principle_count', 0)
        ),
        'uncovered_principle_count': int(
            principle_backend_summary.get('uncovered_principle_count', 0)
        ),
    }
    return {
        'generated_at_utc': utc_now(),
        'summary': summary,
        'policy': policy_inventory,
        'pre_commit': pre_commit_inventory,
        'justfile': justfile_inventory,
        'lint_configs': lint_config_inventory,
        'external_quality_tools': external_quality_tool_inventory,
        'principle_tool_backends': principle_backend_inventory,
        'tool_stacks': tool_stack_inventory,
        'script_coverage': script_inventory,
    }


def _normalize_json_for_compare(payload: Dict[str, object]) -> str:
    """Normalize JSON payload for stable comparisons."""
    normalized = dict(payload)
    normalized.pop('generated_at_utc', None)
    return json.dumps(normalized, indent=2, sort_keys=True) + '\n'


def _normalize_markdown_for_compare(content: str) -> str:
    """Normalize markdown content for stable comparisons."""
    lines: List[str] = []
    for line in content.splitlines():
        lines.append(line.rstrip())
    return '\n'.join(lines).strip() + '\n'


def _ensure_parent(path: Path) -> Path:
    """Ensure output parent exists and return absolute path."""
    root = repo_root()
    absolute = path if path.is_absolute() else (root / path)
    absolute.parent.mkdir(parents=True, exist_ok=True)
    return absolute


def _resolve_artifact_path(path: Path, *, root: Path) -> Path:
    """Resolve a possibly-relative artifact path against the repo root."""
    return path if path.is_absolute() else (root / path)


def _collect_side_artifact_issues(root: Path) -> List[str]:
    """Return deprecated artifact and placeholder drift issues."""
    issues: List[str] = []
    for rel in _DEPRECATED_ARTIFACT_PATHS:
        if (root / rel).exists():
            issues.append(f'deprecated_artifact_present:{rel.as_posix()}')
    for rel in _PLACEHOLDER_PATHS:
        path = root / rel
        if not path.exists():
            issues.append(f'missing_placeholder:{rel.as_posix()}')
            continue
        if path.stat().st_size > 0:
            issues.append(f'placeholder_not_empty:{rel.as_posix()}')
    return issues


def _normalize_side_artifacts(root: Path) -> None:
    """Remove deprecated artifacts and restore empty placeholder files."""
    for rel in _DEPRECATED_ARTIFACT_PATHS:
        path = root / rel
        if path.exists():
            path.unlink()
    for rel in _PLACEHOLDER_PATHS:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        write_text(path, '', encoding='utf-8')


def _collect_reserved_output_target_issues(
    *,
    output_json: Path,
    output_md: Path,
    root: Path,
) -> List[str]:
    """Reject output targets that overlap deprecated or placeholder artifact paths."""
    reserved = {rel.as_posix() for rel in (*_DEPRECATED_ARTIFACT_PATHS, *_PLACEHOLDER_PATHS)}
    issues: List[str] = []
    for label, candidate in (('output_json', output_json), ('output_md', output_md)):
        resolved = _resolve_artifact_path(candidate, root=root)
        try:
            rel = resolved.relative_to(root).as_posix()
        except ValueError:
            continue
        if rel in reserved:
            issues.append(f'reserved_output_target:{label}:{rel}')
    return issues


def _check_artifacts(
    *,
    payload: Dict[str, object],
    markdown: str,
    output_json: Path,
    output_md: Path,
    root: Optional[Path] = None,
) -> int:
    """Check artifact drift without writing."""
    active_root = repo_root() if root is None else root
    json_path = _resolve_artifact_path(output_json, root=active_root)
    md_path = _resolve_artifact_path(output_md, root=active_root)
    expected_json = _normalize_json_for_compare(payload)
    expected_md = _normalize_markdown_for_compare(markdown)
    current_json = ''
    current_md = ''
    if json_path.exists():
        try:
            parsed = json.loads(read_text(json_path, encoding='utf-8', errors='replace'))
            if isinstance(parsed, dict):
                current_json = _normalize_json_for_compare(parsed)
        except json.JSONDecodeError:
            current_json = ''
    if md_path.exists():
        current_md = _normalize_markdown_for_compare(
            read_text(md_path, encoding='utf-8', errors='replace')
        )
    mismatches = []
    if current_json != expected_json:
        mismatches.append(json_path.as_posix())
    if current_md != expected_md:
        mismatches.append(md_path.as_posix())
    side_issues = _collect_side_artifact_issues(active_root)
    if mismatches or side_issues:
        emit_line('Quality tooling inventory artifacts are out of date:')
        for path in mismatches:
            emit_line(f'- {path}')
        for issue in side_issues:
            emit_line(f'- {issue}')
        return 1
    emit_line('Quality tooling inventory artifacts are up to date.')
    return 0


def _write_artifacts(
    *,
    payload: Dict[str, object],
    markdown: str,
    output_json: Path,
    output_md: Path,
    root: Optional[Path] = None,
) -> None:
    """Write inventory artifacts."""
    active_root = repo_root() if root is None else root
    json_path = (
        _ensure_parent(output_json)
        if root is None
        else _resolve_artifact_path(output_json, root=active_root)
    )
    md_path = (
        _ensure_parent(output_md)
        if root is None
        else _resolve_artifact_path(output_md, root=active_root)
    )
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    write_text(json_path, json.dumps(payload, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    write_text(md_path, markdown, encoding='utf-8')
    _normalize_side_artifacts(active_root)


def _run(args: SimpleNamespace) -> int:
    """Execute inventory generate/check workflow."""
    root = repo_root()
    reserved_target_issues = _collect_reserved_output_target_issues(
        output_json=args.output,
        output_md=args.output_md,
        root=root,
    )
    if reserved_target_issues:
        emit_line('Quality tooling inventory output targets are invalid:')
        for issue in reserved_target_issues:
            emit_line(f'- {issue}')
        return 1
    payload = _build_payload(root)
    output_md = args.output_md if args.output_md.is_absolute() else (root / args.output_md)
    markdown = format_markdown(
        output_md,
        render_markdown(payload),
        config_dir=resolve_mdformat_config_dir(root),
    )
    if bool(args.check):
        return _check_artifacts(
            payload=payload,
            markdown=markdown,
            output_json=args.output,
            output_md=args.output_md,
            root=root,
        )
    _write_artifacts(
        payload=payload,
        markdown=markdown,
        output_json=args.output,
        output_md=args.output_md,
        root=root,
    )
    emit_line(
        'Quality tooling inventory generated: json={0} md={1}'.format(args.output, args.output_md)
    )
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run CLI."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

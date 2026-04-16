"""Compile or explicitly execute a governance proof plan for changed paths."""

# ============================================================================
# Imports
# ============================================================================

import os
import shlex
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.config.loaders.files import append_jsonl_mapping
from di_effect_stdlib.config.loaders.files import write_json_mapping
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.chronicle_runtime import CHRONICLE_PATH_DEFAULT
from di_effect_tooling.repo.chronicle_runtime import CHRONICLE_TAO_REF
from di_effect_tooling.repo.chronicle_runtime import project_plan_chronicle_event
from di_effect_tooling.repo.chronicle_runtime import project_proof_chronicle_event
from di_effect_tooling.repo.chronicle_runtime import project_run_chronicle_event
from di_effect_tooling.repo.chronicle_runtime import resolve_primary_worktree_root
from di_effect_tooling.repo.chronicle_runtime import resolve_shared_chronicle_file
from di_effect_tooling.repo.governance_kernel.api import compile_governance_plan
from di_effect_tooling.repo.governance_kernel.api import normalize_governance_path
from di_effect_tooling.repo.governance_kernel.pivots import load_governance_kernel_profile
from di_effect_tooling.repo.governance_kernel.pivots import plan_pivot_ids
from di_effect_tooling.repo.governance_kernel.support import _planned_transition_rows
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
SYSTEM_PIVOT_PATH = 'system/pivots.toml'
SYSTEM_PIVOT_EXTRA_PROOF_IDS = (
    'kernel-bootstrap-validate',
    'principle-coverage-validate',
    'principle-registry-validate',
)
_ORDERED_STAGES = ('scaffold', 'edit', 'commit', 'push', 'ci_fast', 'ci_full', 'scheduled')
_CHANGED_FILES_MANIFEST_ENV = 'DI_EFFECT_CHANGED_FILES_MANIFEST'
_PROOF_CHANGED_FILES_MANIFEST_DIR = Path('var') / 'tmp' / 'universal_gate'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Compile or explicitly execute a governance proof plan for changed paths.',
    add_completion=False,
)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to route (defaults to git diff).',
)

STAGE_OPTION = typer.Option(
    'commit',
    '--stage',
    help='Governance stage to compile.',
)

BASE_OPTION = typer.Option(
    None,
    '--base',
    help='Git base ref for diff when no explicit paths are provided.',
)

HEAD_OPTION = typer.Option(
    None,
    '--head',
    help='Git head ref for diff when no explicit paths are provided.',
)

ALL_OPTION = typer.Option(
    False,
    '--all',
    help='Compile against all tracked and untracked repo files.',
)

PLAN_JSON_OPTION = typer.Option(
    None,
    '--plan-json',
    help='Plan JSON output path override.',
)

CHRONICLE_JSONL_OPTION = typer.Option(
    None,
    '--chronicle-jsonl',
    help='Chronicle JSONL output path override.',
)

SOURCE_OPTION = typer.Option(
    'manual_cli',
    '--source',
    help='Caller source label for chronicle entries (for example: hook_pre_commit, hook_pre_push, ci_pipeline).',
)

EXECUTE_OPTION = typer.Option(
    False,
    '--execute',
    help='Execute selected proof-set commands after plan compilation.',
)


@app.command()
def run(
    ctx: typer.Context,
    paths: List[Path] = PATHS_ARGUMENT,
    stage: str = STAGE_OPTION,
    base: Optional[str] = BASE_OPTION,
    head: Optional[str] = HEAD_OPTION,
    all_paths: bool = ALL_OPTION,
    plan_json: Optional[str] = PLAN_JSON_OPTION,
    chronicle_jsonl: Optional[str] = CHRONICLE_JSONL_OPTION,
    source: str = SOURCE_OPTION,
    execute: bool = EXECUTE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Compile one governance plan and optionally execute its proof commands."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        paths=paths,
        stage=stage,
        base=base,
        head=head,
        all_paths=all_paths,
        plan_json=plan_json,
        chronicle_jsonl=chronicle_jsonl,
        source=source,
        execute=execute,
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Compile the universal gate plan and optionally execute it."""
    root = repo_root()
    profile = load_governance_kernel_profile(root)
    compiler = profile.get('compiler', {}) if isinstance(profile.get('compiler'), dict) else {}
    plan_json_path = _resolve_output_path(root, args.plan_json, compiler.get('plan_json'))
    chronicle_path = _resolve_chronicle_output_path(
        root,
        override=_resolve_chronicle_output_override(args),
        configured=compiler.get('chronicle_jsonl') or CHRONICLE_PATH_DEFAULT,
    )
    source = _resolve_source(getattr(args, 'source', None))
    plan: Optional[Dict[str, object]] = None
    try:
        paths = _resolve_paths(args, root)
        if paths is None:
            append_jsonl_mapping(
                chronicle_path,
                project_run_chronicle_event(
                    stage=args.stage,
                    source=source,
                    mode='observe',
                    judgment='failed',
                    reason='changed_path_resolution_failed',
                    inscription_refs=(),
                    tao_ref=CHRONICLE_TAO_REF,
                ),
                ensure_parent=True,
            )
            emit_line('Unable to resolve changed paths from git diff.')
            return 1
        plan = compile_governance_plan(profile, paths, stage=args.stage)
        mode = 'execute' if bool(getattr(args, 'execute', False)) else 'observe'
        plan['mode'] = mode
        _enrich_plan_payload(plan, profile=profile)
        write_json_mapping(
            plan_json_path,
            plan,
            indent=2,
            ensure_ascii=True,
            sort_keys=True,
            ensure_parent=True,
        )
        append_jsonl_mapping(
            chronicle_path,
            project_plan_chronicle_event(
                plan,
                source=source,
                tao_ref=CHRONICLE_TAO_REF,
            ),
            ensure_parent=True,
        )
        if mode == 'execute':
            code, detail = _execute_proof_sets(plan, root, chronicle_path, source=source)
            append_jsonl_mapping(
                chronicle_path,
                project_run_chronicle_event(
                    stage=str(plan.get('stage') or args.stage),
                    source=source,
                    mode=mode,
                    judgment='success' if code == 0 else 'failed',
                    reason='' if code == 0 else 'proof_command_failed',
                    plan=plan,
                    detail=detail,
                    tao_ref=CHRONICLE_TAO_REF,
                ),
                ensure_parent=True,
            )
            _emit_summary(plan, plan_json_path, chronicle_path, source=source)
            if code != 0:
                emit_line('Universal gate proof execution failed: {0}'.format(detail))
            return code
        append_jsonl_mapping(
            chronicle_path,
            project_run_chronicle_event(
                stage=str(plan.get('stage') or args.stage),
                source=source,
                mode=mode,
                judgment='success',
                reason='',
                plan=plan,
                tao_ref=CHRONICLE_TAO_REF,
            ),
            ensure_parent=True,
        )
        _emit_summary(plan, plan_json_path, chronicle_path, source=source)
        return 0
    except Exception as exc:  # noqa: BLE001 - CLI should emit stable failure chronicle
        append_jsonl_mapping(
            chronicle_path,
            project_run_chronicle_event(
                stage=str(getattr(args, 'stage', '') or ''),
                source=source,
                mode='execute' if bool(getattr(args, 'execute', False)) else 'observe',
                judgment='failed',
                reason='unexpected_error',
                plan=plan,
                detail=str(exc),
                tao_ref=CHRONICLE_TAO_REF,
            ),
            ensure_parent=True,
        )
        emit_line('Universal gate failed: {0}'.format(exc))
        return 1


def _resolve_paths(args: SimpleNamespace, root: Path) -> Optional[List[str]]:
    """Resolve target paths from explicit input, git diff, or full repo scan."""
    raw_paths = list(args.paths or [])
    if getattr(args, 'all_paths', False):
        all_paths = _all_repo_paths(root)
        if all_paths is None:
            return None
        return all_paths
    if raw_paths:
        return [_normalize_explicit_path(root, item) for item in raw_paths]
    changed = git_changed_files(root, args.base, args.head)
    if changed is None:
        return None
    return [normalize_governance_path(item) for item in changed]


def _all_repo_paths(root: Path) -> Optional[List[str]]:
    """Return all tracked and untracked repo paths via git."""
    result = run_command(
        ['git', 'ls-files', '--cached', '--others', '--exclude-standard'],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
    )
    if result.returncode != 0:
        return None
    paths = []
    seen = set()
    for raw in str(result.stdout or '').splitlines():
        token = normalize_governance_path(raw)
        if not token or token in seen:
            continue
        seen.add(token)
        paths.append(token)
    return paths


def _normalize_explicit_path(root: Path, path: Path) -> str:
    """Normalize one explicit CLI path to repo-relative form."""
    candidate = path if path.is_absolute() else (root / path)
    try:
        resolved = candidate.resolve()
    except OSError:
        resolved = candidate
    try:
        return resolved.relative_to(root).as_posix()
    except ValueError:
        return normalize_governance_path(path.as_posix())


def _resolve_output_path(root: Path, override: Optional[str], configured: object) -> Path:
    """Resolve one output path from CLI override or profile default."""
    raw = str(override or configured or '').strip()
    if not raw:
        raise ValueError('Universal gate output path is not configured.')
    candidate = Path(raw)
    if candidate.is_absolute():
        return candidate
    return (root / candidate).resolve()


def _resolve_chronicle_output_path(
    root: Path, *, override: Optional[str], configured: object
) -> Path:
    """Resolve one Chronicle output path with shared-worktree defaults."""
    if override:
        return _resolve_output_path(root, override, None)
    configured_token = str(configured or '').strip()
    if not configured_token or configured_token == CHRONICLE_PATH_DEFAULT:
        return resolve_shared_chronicle_file(root)
    candidate = Path(configured_token)
    if candidate.is_absolute():
        return candidate
    primary_root = resolve_primary_worktree_root(root)
    base_root = primary_root or root
    return (base_root / candidate).resolve()


def _enrich_plan_payload(plan: Dict[str, object], *, profile: Dict[str, object]) -> None:
    """Normalize one plan payload and recover selective proof rows."""
    _augment_system_pivot_proofs(plan, profile=profile)
    plan['pivots'] = [{'id': pivot_id} for pivot_id in plan_pivot_ids(plan)]
    _refresh_transition_rows(plan)
    summary = plan.get('summary')
    if isinstance(summary, dict):
        summary['transition_count'] = len(plan.get('transitions', []))
        summary['proof_set_count'] = len(plan.get('proof_sets', []))
        summary['projection_count'] = len(plan.get('projections', []))
        summary['construction_set_count'] = len(plan.get('construction_sets', []))


def _refresh_transition_rows(plan: Dict[str, object]) -> None:
    """Rebuild transition rows after plan enrichment mutates selected closures."""
    plan['transitions'] = _planned_transition_rows(
        stage=str(plan.get('stage') or '').strip(),
        paths=plan.get('paths') if isinstance(plan.get('paths'), list) else (),
        resolutions=plan.get('resolved_paths')
        if isinstance(plan.get('resolved_paths'), list)
        else (),
        subject_ids=_plan_row_ids(plan, 'subjects'),
        claim_ids=_plan_row_ids(plan, 'claims'),
        principle_ids=_plan_row_ids(plan, 'principles'),
        proof_ids=_plan_row_ids(plan, 'proof_sets'),
        projection_ids=_plan_row_ids(plan, 'projections'),
        construction_ids=_plan_row_ids(plan, 'construction_sets'),
    )


def _augment_system_pivot_proofs(plan: Dict[str, object], *, profile: Dict[str, object]) -> None:
    """Recover the missing kernel proof trio for pivot-native system surfaces."""
    paths = plan.get('paths', [])
    if not isinstance(paths, list) or SYSTEM_PIVOT_PATH not in paths:
        return
    proof_rows = plan.get('proof_sets')
    if not isinstance(proof_rows, list):
        return
    raw_proof_sets = profile.get('proof_sets')
    if not isinstance(raw_proof_sets, dict):
        return
    existing = {str(item.get('id') or '').strip() for item in proof_rows if isinstance(item, dict)}
    for proof_id in SYSTEM_PIVOT_EXTRA_PROOF_IDS:
        if proof_id in existing:
            continue
        payload = raw_proof_sets.get(proof_id)
        if not isinstance(payload, dict):
            continue
        proof_rows.append(_plan_proof_row(proof_id, payload))
        existing.add(proof_id)
    proof_rows.sort(key=_proof_row_sort_key)


def _plan_proof_row(proof_id: str, payload: Dict[str, object]) -> Dict[str, object]:
    """Return one plan-form proof-set row from profile payload."""
    return {
        'id': str(proof_id or '').strip(),
        'description': str(payload.get('description') or ''),
        'earliest_stage': str(payload.get('earliest_stage') or ''),
        'supports_changed_only': bool(payload.get('supports_changed_only')),
        'runtime_requirement': str(payload.get('runtime_requirement') or ''),
        'path_scopes': list(payload.get('path_scopes', []))
        if isinstance(payload.get('path_scopes'), list)
        else [],
        'commands': list(payload.get('commands', []))
        if isinstance(payload.get('commands'), list)
        else [],
    }


def _proof_row_sort_key(row: object) -> Tuple[int, str]:
    """Sort plan proof rows by stage and stable identifier."""
    if not isinstance(row, dict):
        return (len(_ORDERED_STAGES), '')
    stage = str(row.get('earliest_stage') or '').strip()
    try:
        stage_index = _ORDERED_STAGES.index(stage)
    except ValueError:
        stage_index = len(_ORDERED_STAGES)
    return (stage_index, str(row.get('id') or '').strip())


def _plan_row_ids(plan: Optional[Dict[str, object]], key: str) -> List[str]:
    """Return ordered ids from one plan row collection."""
    if not isinstance(plan, dict):
        return []
    rows = plan.get(key)
    if not isinstance(rows, list):
        return []
    values = []
    for item in rows:
        if not isinstance(item, dict):
            continue
        token = str(item.get('id') or '').strip()
        if token:
            values.append(token)
    return values


def _execute_proof_sets(
    plan: Dict[str, object],
    root: Path,
    chronicle_path: Path,
    *,
    source: str,
) -> Tuple[int, str]:
    """Execute proof-set commands in plan order and stop on first failure."""
    proof_sets = plan.get('proof_sets')
    if not isinstance(proof_sets, list):
        return 0, ''
    stage = str(plan.get('stage') or '').strip()
    proof_env = _proof_command_env(root, plan)
    for proof_set in proof_sets:
        if not isinstance(proof_set, dict):
            continue
        proof_set_id = str(proof_set.get('id') or '').strip()
        commands = proof_set.get('commands')
        if not isinstance(commands, list):
            continue
        for command in commands:
            command_text = str(command or '').strip()
            if not command_text:
                continue
            emit_line(
                'Executing proof set {0}: {1}'.format(
                    proof_set_id or '<unknown>',
                    command_text,
                )
            )
            result = run_command(_split_command(command_text), cwd=root, env=proof_env)
            return_code = int(getattr(result, 'returncode', 0) or 0)
            append_jsonl_mapping(
                chronicle_path,
                project_proof_chronicle_event(
                    stage=stage,
                    source=source,
                    proof_set_id=proof_set_id,
                    command=command_text,
                    judgment='success' if return_code == 0 else 'failed',
                    return_code=return_code,
                    plan=plan,
                    tao_ref=CHRONICLE_TAO_REF,
                ),
                ensure_parent=True,
            )
            if return_code != 0:
                detail = 'proof_set={0}; command={1}; return_code={2}'.format(
                    proof_set_id or '<unknown>',
                    command_text,
                    return_code,
                )
                return return_code or 1, detail
    return 0, ''


def _proof_command_env(root: Path, plan: Dict[str, object]) -> Dict[str, str]:
    """Return execution env for proof commands, including changed-file scope."""
    env = dict(os.environ)
    manifest_path = _write_proof_changed_files_manifest(root, plan)
    if manifest_path is None:
        env.pop(_CHANGED_FILES_MANIFEST_ENV, None)
        return env
    env[_CHANGED_FILES_MANIFEST_ENV] = str(manifest_path)
    return env


def _write_proof_changed_files_manifest(root: Path, plan: Dict[str, object]) -> Optional[Path]:
    """Write a changed-files manifest for proof commands when the plan has scoped paths."""
    raw_paths = plan.get('paths')
    if not isinstance(raw_paths, list):
        return None
    items: List[str] = []
    seen = set()
    for item in raw_paths:
        token = str(item or '').strip().replace('\\', '/')
        if not token or token in seen:
            continue
        seen.add(token)
        items.append(token)
    if not items:
        return None
    manifest_dir = root / _PROOF_CHANGED_FILES_MANIFEST_DIR
    manifest_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = manifest_dir / 'changed-files-{0}-{1}.txt'.format(
        os.getpid(),
        int(time.time() * 1000000),
    )
    payload = '\n'.join(items) + '\n'
    write_text(manifest_path, payload, encoding='utf-8', newline='\n')
    return manifest_path


def _split_command(command: str) -> List[str]:
    """Split one proof command string into argv tokens."""
    return list(shlex.split(str(command), posix=False))


def _emit_summary(plan: dict, plan_json_path: Path, chronicle_path: Path, *, source: str) -> None:
    """Emit a concise observe-mode summary."""
    summary = plan.get('summary', {}) if isinstance(plan.get('summary'), dict) else {}
    mode = str(plan.get('mode') or 'observe').strip() or 'observe'
    emit_line('Universal gate {0} plan compiled.'.format(mode))
    emit_line('Source: {0}'.format(source))
    emit_line('Stage: {0}'.format(plan.get('stage')))
    emit_line('Paths: {0}'.format(summary.get('path_count', 0)))
    emit_line('Transitions: {0}'.format(_join_ids(plan.get('transitions', []))))
    emit_line('Subjects: {0}'.format(_join_ids(plan.get('subjects', []))))
    emit_line('Claims: {0}'.format(_join_ids(plan.get('claims', []))))
    emit_line('Principles: {0}'.format(_join_ids(plan.get('principles', []))))
    emit_line('Proof sets: {0}'.format(_join_ids(plan.get('proof_sets', []))))
    emit_line('Projections: {0}'.format(_join_ids(plan.get('projections', []))))
    emit_line('Construction sets: {0}'.format(_join_ids(plan.get('construction_sets', []))))
    emit_line('Plan JSON: {0}'.format(plan_json_path.as_posix()))
    emit_line('Chronicle JSONL: {0}'.format(chronicle_path.as_posix()))


def _resolve_source(value: object) -> str:
    """Normalize one caller source token for chronicle entries."""
    token = str(value or '').strip().replace(' ', '_')
    return token or 'manual_cli'


def _resolve_chronicle_output_override(args: SimpleNamespace) -> Optional[str]:
    """Return the explicit chronicle output override."""
    chronicle_jsonl = getattr(args, 'chronicle_jsonl', None)
    if chronicle_jsonl:
        return str(chronicle_jsonl)
    return None


def _join_ids(items: object) -> str:
    """Render comma-separated ids from a list of payload objects."""
    if not isinstance(items, list) or not items:
        return 'none'
    values = []
    for item in items:
        if not isinstance(item, dict):
            continue
        token = str(item.get('id') or '').strip()
        if token:
            values.append(token)
    return ', '.join(values) if values else 'none'


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

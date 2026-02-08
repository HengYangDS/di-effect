"""Run policy gates for SSOT alignment and dependency hygiene."""

import argparse
from datetime import datetime
from datetime import timezone
import subprocess
import sys
from pathlib import Path
from typing import List
from typing import Optional
from typing import TextIO

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._script_utils import apply_pythonpath  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Run di-effect policy gates.')
    parser.add_argument('--verbose-output', action='store_true')
    parser.add_argument('--sync-upstream', action='store_true')
    parser.add_argument('--upstream-root', default=None)
    parser.add_argument('--evidence-dir', default=None)
    parser.add_argument('--evidence-tag', default=None)
    args = parser.parse_args()
    if args.upstream_root and not args.sync_upstream:
        parser.error('--upstream-root requires --sync-upstream')
    if args.evidence_dir and args.evidence_tag:
        parser.error('--evidence-dir and --evidence-tag are mutually exclusive')
    return args


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _write_log(handle: TextIO, message: str) -> None:
    handle.write(message + '\n')
    handle.flush()


def _emit(message: str, log_handle: Optional[TextIO]) -> None:
    print(message, flush=True)
    if log_handle:
        _write_log(log_handle, message)


def _resolve_evidence_dir(root: Path, args: argparse.Namespace) -> Optional[Path]:
    if args.evidence_tag:
        return root / 'var' / 'evidence' / args.evidence_tag
    if args.evidence_dir:
        path = Path(args.evidence_dir)
        if not path.is_absolute():
            path = root / path
        return path
    return None


def run_command(command: List[str], env: dict, cwd: Path, log_handle: Optional[TextIO]) -> int:
    if not log_handle:
        result = subprocess.run(command, check=False, env=env, cwd=str(cwd))
        return result.returncode
    proc = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding='utf-8',
        errors='replace',
        env=env,
        cwd=str(cwd),
    )
    assert proc.stdout is not None
    for line in proc.stdout:
        log_handle.write(line)
        log_handle.flush()
        sys.stdout.write(line)
        sys.stdout.flush()
    return proc.wait()


def main() -> int:
    args = parse_args()
    root = repo_root()
    env = apply_pythonpath()
    evidence_dir = _resolve_evidence_dir(root, args)
    log_handle = None

    if evidence_dir:
        evidence_dir.mkdir(parents=True, exist_ok=True)
        log_handle = (evidence_dir / 'policy-gates.log').open('w', encoding='utf-8', newline='\n')
        _write_log(log_handle, f'started_at={_utc_now()}')
        if args.evidence_dir:
            _write_log(log_handle, f'evidence_dir={evidence_dir}')
        if args.evidence_tag:
            _write_log(log_handle, f'evidence_tag={args.evidence_tag}')

    if args.verbose_output:
        _emit(f'PYTHONPATH={env["PYTHONPATH"]}', log_handle)

    appendix_command = [sys.executable, 'scripts/generate/generate_policy_appendix.py']
    if args.sync_upstream:
        appendix_command.append('--sync-upstream')
    if args.upstream_root:
        appendix_command.extend(['--upstream-root', args.upstream_root])

    steps = [
        ('Validate policy registry', [sys.executable, 'scripts/checks/validate_policy_registry.py']),
        ('Export policy registry JSON', [sys.executable, 'scripts/generate/export_policy_registry_json.py']),
        ('Generate policy appendix', appendix_command),
        ('Check optional requirements', [sys.executable, 'scripts/generate/generate_optional_requirements.py', '--check']),
        (
            'Check optional requirement groups',
            [sys.executable, 'scripts/generate/generate_optional_requirement_groups.py', '--check'],
        ),
        (
            'Check package metadata policy tables',
            [sys.executable, 'scripts/sync/sync_package_metadata_policy.py', '--check'],
        ),
        ('Check dev requirements', [sys.executable, 'scripts/generate/generate_dev_requirements.py', '--check']),
        ('Check tooling lists', [sys.executable, 'scripts/sync/sync_tooling_lists.py', '--check']),
        ('Check optional dependency usage', [sys.executable, 'scripts/checks/check_optional_dependencies.py']),
        ('Check optional extras', [sys.executable, 'scripts/checks/check_optional_extras.py']),
        ('Check dependency consistency', [sys.executable, 'scripts/checks/check_dependency_consistency.py']),
        ('Check package metadata', [sys.executable, 'scripts/checks/check_package_metadata.py']),
        ('Check package build targets', [sys.executable, 'scripts/checks/check_package_build_targets.py']),
        ('Check Python 3.6 compatibility', [sys.executable, 'scripts/checks/check_py36_compat.py']),
        (
            'Check TypeVar imports',
            [sys.executable, 'scripts/checks/check_typevar_imports.py', 'packages/di-effect-core/src/di_effect_core'],
        ),
        ('Check compat imports', [sys.executable, 'scripts/checks/check_compat_imports.py']),
        ('Check tier dependencies', [sys.executable, 'scripts/checks/check_tier_dependencies.py']),
        ('Check internal imports', [sys.executable, 'scripts/checks/check_internal_imports.py']),
        ('Check BOM markers', [sys.executable, 'scripts/checks/check_bom.py']),
        ('Check doc naming', [sys.executable, 'scripts/checks/check_doc_naming.py']),
        ('Check root artifacts', [sys.executable, 'scripts/checks/check_root_artifacts.py']),
        ('Check tools state', [sys.executable, 'scripts/checks/check_tools_state.py']),
        ('Check legacy artifact paths', [sys.executable, 'scripts/checks/check_legacy_artifact_paths.py']),
        ('Check Mermaid label length', [sys.executable, 'scripts/checks/check_mermaid_label_len.py', '--root', 'docs/ssot']),
        ('Check doc anchors', [sys.executable, 'scripts/checks/check_doc_anchors.py']),
        ('Check doc registry', [sys.executable, 'scripts/checks/check_doc_registry.py']),
        ('Check ADR metadata', [sys.executable, 'scripts/checks/check_adr_metadata.py']),
        ('Check superseded ADR references', [sys.executable, 'scripts/checks/check_superseded_adr_refs.py']),
        ('Check markdown line breaks', [sys.executable, 'scripts/checks/check_markdown_line_breaks.py']),
        ('Check markdown format', [sys.executable, 'scripts/checks/check_markdown_format.py']),
        ('Check markdown structure', [sys.executable, 'scripts/checks/check_markdown_structure.py']),
        ('Check SSOT metadata', [sys.executable, 'scripts/checks/check_ssot_metadata.py']),
        ('Check pipeline specs', [sys.executable, 'scripts/checks/check_pipeline_specs.py']),
        ('Check version history', [sys.executable, 'scripts/checks/check_version_history.py']),
        ('Check CJK in SSOT docs', [sys.executable, 'scripts/checks/check_no_cjk.py']),
        ('Check design doc counts', [sys.executable, 'scripts/sync/update_design_doc_counts.py', '--check']),
        ('Validate core architecture', [sys.executable, 'scripts/checks/validate_architecture.py']),
    ]

    try:
        for label, command in steps:
            _emit(f'{label}...', log_handle)
            exit_code = run_command(command, env, root, log_handle)
            if exit_code != 0:
                return exit_code

        _emit('Policy gates completed successfully.', log_handle)
        return 0
    finally:
        if log_handle:
            _write_log(log_handle, f'finished_at={_utc_now()}')
            log_handle.close()


if __name__ == '__main__':
    raise SystemExit(main())

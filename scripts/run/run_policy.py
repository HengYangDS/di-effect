"""Run policy gates for SSOT alignment and dependency hygiene."""

import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._evidence import EVIDENCE_DIR_OPTION  # noqa: E402
from scripts._shared._evidence import EVIDENCE_TAG_OPTION  # noqa: E402
from scripts._shared._evidence import EvidenceSession  # noqa: E402
from scripts._shared._evidence import validate_evidence_options  # noqa: E402
from scripts._shared._script_utils import apply_pythonpath  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402
from scripts._shared._typer import typer  # noqa: E402


app = typer.Typer(help='Run di-effect policy gates.', add_completion=False)


def run_command(command: List[str], env: dict, cwd: Path, evidence: EvidenceSession) -> int:
    return evidence.run_command(command, env=env, cwd=cwd)


@app.command()
def run(
    verbose_output: bool = typer.Option(False, '--verbose-output', help='Print PYTHONPATH.'),
    evidence_dir: Optional[str] = EVIDENCE_DIR_OPTION,
    evidence_tag: Optional[str] = EVIDENCE_TAG_OPTION,
) -> int:
    validate_evidence_options(evidence_dir, evidence_tag)
    args = SimpleNamespace(
        verbose_output=verbose_output,
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
    )
    root = repo_root()
    env = apply_pythonpath()
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='policy-gates.log',
        metadata={'tool': 'run_policy'},
    )

    if args.verbose_output:
        evidence.emit(f'PYTHONPATH={env["PYTHONPATH"]}')

    appendix_command = [sys.executable, 'scripts/generate/generate_policy_appendix.py']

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
        ('Check var layout', [sys.executable, 'scripts/checks/check_var_layout.py']),
        ('Check tools state', [sys.executable, 'scripts/checks/check_tools_state.py']),
        ('Check test layout', [sys.executable, 'scripts/checks/check_test_layout.py']),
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

    exit_code = 0
    try:
        for label, command in steps:
            evidence.emit(f'{label}...')
            exit_code = run_command(command, env, root, evidence)
            if exit_code != 0:
                break

        if exit_code == 0:
            evidence.emit('Policy gates completed successfully.')
        return exit_code
    finally:
        status = 'success' if exit_code == 0 else 'failed'
        evidence.record_latest(
            'policy_gates',
            extra={'status': status, 'exit_code': exit_code},
        )
        evidence.close(status=status, exit_code=exit_code)


def main() -> int:
    return app()


if __name__ == '__main__':
    raise SystemExit(main())

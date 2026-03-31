"""Tests for scripts.checks.check_tool_stack_drift."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Tuple
from unittest.mock import ANY

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from di_effect_tooling.repo.tool_stack_registry_policy import ToolStackLauncherProfile
from di_effect_tooling.repo.tool_stack_registry_policy import ToolStackRegistryEntry
from scripts.checks import check_tool_stack_drift

# ============================================================================
# Tests
# ============================================================================


def _entry(
    name: str,
    *,
    area: str = 'runtime_foundations',
    tier: str = 'extended',
    proof_lane: str = 'manual',
    default_enabled: bool = False,
    readme: str = '',
    compose: Tuple[str, ...] = (),
    launcher: str = 'readme-only',
    launcher_profiles: Tuple[ToolStackLauncherProfile, ...] = (),
) -> ToolStackRegistryEntry:
    return ToolStackRegistryEntry(
        name=name,
        area=area,
        tier=tier,
        proof_lane=proof_lane,
        default_enabled=default_enabled,
        readme=readme,
        compose=compose,
        launcher=launcher,
        launcher_profiles=launcher_profiles,
    )


def test_resolve_scan_paths_filters_to_governed_scope(tmp_path: Path):
    justfile = tmp_path / 'justfile'
    hook = tmp_path / '.githooks' / 'pre-commit'
    script_file = tmp_path / 'scripts' / 'checks' / 'demo.py'
    package_file = tmp_path / 'packages' / 'demo' / 'src' / 'demo.py'
    ci_doc = tmp_path / '.config' / 'ci' / 'README.md'
    doc_file = tmp_path / 'docs' / 'guide.md'
    hook.parent.mkdir(parents=True, exist_ok=True)
    script_file.parent.mkdir(parents=True, exist_ok=True)
    package_file.parent.mkdir(parents=True, exist_ok=True)
    ci_doc.parent.mkdir(parents=True, exist_ok=True)
    doc_file.parent.mkdir(parents=True, exist_ok=True)
    for path in (justfile, hook, script_file, package_file, ci_doc, doc_file):
        path.write_text('ok\n', encoding='utf-8')

    args = check_tool_stack_drift._parse_args(  # noqa: SLF001
        [
            justfile.as_posix(),
            hook.as_posix(),
            script_file.as_posix(),
            package_file.as_posix(),
            ci_doc.as_posix(),
            doc_file.as_posix(),
        ]
    )
    resolved = check_tool_stack_drift._resolve_scan_paths(tmp_path, args)  # noqa: SLF001

    assert resolved == sorted(
        [
            justfile.resolve(),
            hook.resolve(),
            script_file.resolve(),
            package_file.resolve(),
            ci_doc.resolve(),
        ],
        key=lambda path: path.as_posix(),
    )


def test_collect_path_issues_flags_hard_coded_compose_path(tmp_path: Path):
    justfile = tmp_path / 'justfile'
    justfile.write_text(
        'docker compose -f tools/autonomy/docker-compose.autonomy-dev.yml up\n',
        encoding='utf-8',
    )

    issues = check_tool_stack_drift._collect_path_issues(justfile, tmp_path)  # noqa: SLF001

    assert issues == ['justfile:1 contains hard-coded autonomy compose path']


def test_collect_path_issues_flags_hard_coded_datahub_compose_path(tmp_path: Path):
    script_path = tmp_path / 'scripts' / 'demo.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text(
        "COMPOSE = 'tools/datahub/docker-compose.datahub.yml'\n",
        encoding='utf-8',
    )

    issues = check_tool_stack_drift._collect_path_issues(script_path, tmp_path)  # noqa: SLF001

    assert issues == ['scripts/demo.py:1 contains hard-coded datahub compose path']


def test_collect_path_issues_flags_hard_coded_autonomy_runtime_image(tmp_path: Path):
    script_path = tmp_path / 'scripts' / 'demo.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    runtime_image = check_tool_stack_drift.autonomy_gate_image()
    script_path.write_text(
        "RUNTIME_IMAGE = '{0}'\n".format(runtime_image),
        encoding='utf-8',
    )

    issues = check_tool_stack_drift._collect_path_issues(script_path, tmp_path)  # noqa: SLF001

    assert issues == ['scripts/demo.py:1 contains hard-coded autonomy runtime image']


def test_collect_path_issues_flags_project_name_but_ignores_user_agent_suffix(tmp_path: Path):
    script_path = tmp_path / 'scripts' / 'demo.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text(
        '\n'.join(
            [
                "PROJECT = 'di-effect-autonomy'",
                "USER_AGENT = 'di-effect-autonomy/1.0 (+https://github.com/)'",
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_tool_stack_drift._collect_path_issues(script_path, tmp_path)  # noqa: SLF001

    assert issues == ['scripts/demo.py:1 contains hard-coded autonomy compose project name']


def test_collect_path_issues_flags_raw_docker_gate_doc_copy(tmp_path: Path):
    doc_path = tmp_path / 'docs' / 'operations/ci-checklist.md'
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text(
        '\n'.join(
            [
                '```bash',
                'docker compose --project-name di-effect-autonomy',
                '-f tools/autonomy/docker-compose.autonomy-dev.yml exec -T gate-ci',
                'python -m scripts.run.run_ci_pipeline --mode full',
                '```',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_tool_stack_drift._collect_path_issues(doc_path, tmp_path)  # noqa: SLF001

    assert issues == [
        'docs/operations/ci-checklist.md:2 contains raw autonomy docker-gate command copy'
    ]


def test_allowed_path_can_hold_canonical_literals(tmp_path: Path):
    allowed = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'tool_stack_defaults.py'
    )
    allowed.parent.mkdir(parents=True, exist_ok=True)
    allowed.write_text(
        "AUTONOMY_COMPOSE_REL = 'tools/autonomy/docker-compose.autonomy-dev.yml'\n",
        encoding='utf-8',
    )

    issues = check_tool_stack_drift._collect_path_issues(allowed, tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_registry_issues_flags_undeclared_tool_directory(tmp_path: Path, monkeypatch):
    alpha = tmp_path / 'tools' / 'alpha'
    beta = tmp_path / 'tools' / 'beta'
    alpha.mkdir(parents=True, exist_ok=True)
    beta.mkdir(parents=True, exist_ok=True)
    (alpha / 'README.md').write_text('# alpha\n', encoding='utf-8')
    (alpha / 'docker-compose.alpha.yml').write_text('name: di-effect-alpha\n', encoding='utf-8')
    monkeypatch.setattr(
        check_tool_stack_drift,
        'TOOL_STACK_REGISTRY',
        (
            _entry(
                'alpha',
                readme='tools/alpha/README.md',
                compose=('tools/alpha/docker-compose.alpha.yml',),
                launcher='compose',
            ),
        ),
    )

    issues = check_tool_stack_drift._collect_registry_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        '.config/tooling/repo/tool_stack_registry.toml: tools/beta/ exists but is not declared'
    ]


def test_collect_registry_issues_flags_declared_stack_missing_directory(
    tmp_path: Path,
    monkeypatch,
):
    monkeypatch.setattr(
        check_tool_stack_drift,
        'TOOL_STACK_REGISTRY',
        (_entry('alpha', readme='tools/alpha/README.md'),),
    )

    issues = check_tool_stack_drift._collect_registry_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        '.config/tooling/repo/tool_stack_registry.toml: stack `alpha` is declared but tools/alpha/ is missing'
    ]


def test_collect_registry_issues_flags_invalid_tier_and_proof_combination(
    tmp_path: Path,
    monkeypatch,
):
    alpha = tmp_path / 'tools' / 'alpha'
    alpha.mkdir(parents=True, exist_ok=True)
    (alpha / 'docker-compose.alpha.yml').write_text('name: di-effect-alpha\n', encoding='utf-8')
    monkeypatch.setattr(
        check_tool_stack_drift,
        'TOOL_STACK_REGISTRY',
        (
            _entry(
                'alpha',
                tier='exploratory',
                proof_lane='default',
                default_enabled=True,
                readme='tools/alpha/README.md',
                compose=('tools/alpha/docker-compose.alpha.yml',),
                launcher='compose',
            ),
        ),
    )

    issues = check_tool_stack_drift._collect_registry_issues(tmp_path)  # noqa: SLF001

    assert (
        '.config/tooling/repo/tool_stack_registry.toml: exploratory stack `alpha` '
        'must not be default_enabled'
    ) in issues
    assert (
        '.config/tooling/repo/tool_stack_registry.toml: exploratory stack `alpha` '
        'must use proof_lane `manual`'
    ) in issues


def test_collect_registry_issues_flags_noncanonical_readme_path(
    tmp_path: Path,
    monkeypatch,
):
    alpha = tmp_path / 'tools' / 'alpha'
    alpha.mkdir(parents=True, exist_ok=True)
    (alpha / 'guide.md').write_text('# alpha\n', encoding='utf-8')
    (alpha / 'docker-compose.alpha.yml').write_text('name: di-effect-alpha\n', encoding='utf-8')
    monkeypatch.setattr(
        check_tool_stack_drift,
        'TOOL_STACK_REGISTRY',
        (
            _entry(
                'alpha',
                readme='tools/alpha/guide.md',
                compose=('tools/alpha/docker-compose.alpha.yml',),
                launcher='compose',
            ),
        ),
    )

    issues = check_tool_stack_drift._collect_registry_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        '.config/tooling/repo/tool_stack_registry.toml: stack `alpha` readme must be '
        'tools/alpha/README.md'
    ]


def test_collect_registry_issues_flags_stack_without_unified_launcher(tmp_path: Path, monkeypatch):
    alpha = tmp_path / 'tools' / 'alpha'
    alpha.mkdir(parents=True, exist_ok=True)
    (alpha / 'README.md').write_text('# alpha\n', encoding='utf-8')
    monkeypatch.setattr(
        check_tool_stack_drift,
        'TOOL_STACK_REGISTRY',
        (_entry('alpha', readme='tools/alpha/README.md'),),
    )

    issues = check_tool_stack_drift._collect_registry_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        '.config/tooling/repo/tool_stack_registry.toml: stack `alpha` has no unified launcher '
        'surface; declare compose or executable launcher metadata'
    ]


def test_collect_registry_issues_flags_registry_compose_drift_against_tools_dir(
    tmp_path: Path,
    monkeypatch,
):
    alpha = tmp_path / 'tools' / 'alpha'
    alpha.mkdir(parents=True, exist_ok=True)
    (alpha / 'README.md').write_text('# alpha\n', encoding='utf-8')
    (alpha / 'docker-compose.alpha.yml').write_text('name: di-effect-alpha\n', encoding='utf-8')
    (alpha / 'docker-compose.beta.yml').write_text('name: di-effect-beta\n', encoding='utf-8')
    monkeypatch.setattr(
        check_tool_stack_drift,
        'TOOL_STACK_REGISTRY',
        (
            _entry(
                'alpha',
                readme='tools/alpha/README.md',
                compose=('tools/alpha/docker-compose.alpha.yml',),
                launcher='compose',
            ),
        ),
    )

    issues = check_tool_stack_drift._collect_registry_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        '.config/tooling/repo/tool_stack_registry.toml: stack `alpha` compose '
        "('tools/alpha/docker-compose.alpha.yml',) != discovered "
        "('tools/alpha/docker-compose.alpha.yml', 'tools/alpha/docker-compose.beta.yml')"
    ]


def test_collect_default_constant_issues_flags_project_name_drift(tmp_path: Path, monkeypatch):
    alpha = tmp_path / 'tools' / 'alpha' / 'docker-compose.alpha.yml'
    alpha.parent.mkdir(parents=True, exist_ok=True)
    alpha.write_text('name: di-effect-alpha\n', encoding='utf-8')
    monkeypatch.setattr(
        check_tool_stack_drift,
        '_default_compose_specs',
        lambda: (
            check_tool_stack_drift.DefaultComposeSpec(
                compose_attr='ALPHA_COMPOSE_REL',
                project_attr='ALPHA_COMPOSE_PROJECT_NAME',
                compose_rel='tools/alpha/docker-compose.alpha.yml',
                project_name='di-effect-alpha-wrong',
            ),
        ),
    )
    monkeypatch.setattr(
        check_tool_stack_drift,
        'TOOL_STACK_REGISTRY',
        (
            _entry(
                'alpha',
                readme='tools/alpha/README.md',
                compose=('tools/alpha/docker-compose.alpha.yml',),
                launcher='compose',
            ),
        ),
    )

    issues = check_tool_stack_drift._collect_default_constant_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack_defaults.py: '
        "ALPHA_COMPOSE_PROJECT_NAME='di-effect-alpha-wrong' != compose declared "
        "'di-effect-alpha' for tools/alpha/docker-compose.alpha.yml"
    ]


def test_collect_default_constant_issues_flags_undeclared_compose_path(
    tmp_path: Path,
    monkeypatch,
):
    alpha = tmp_path / 'tools' / 'alpha' / 'docker-compose.alpha.yml'
    alpha.parent.mkdir(parents=True, exist_ok=True)
    alpha.write_text('name: di-effect-alpha\n', encoding='utf-8')
    monkeypatch.setattr(
        check_tool_stack_drift,
        '_default_compose_specs',
        lambda: (
            check_tool_stack_drift.DefaultComposeSpec(
                compose_attr='ALPHA_COMPOSE_REL',
                project_attr='ALPHA_COMPOSE_PROJECT_NAME',
                compose_rel='tools/alpha/docker-compose.alpha.yml',
                project_name='di-effect-alpha',
            ),
        ),
    )
    monkeypatch.setattr(check_tool_stack_drift, 'TOOL_STACK_REGISTRY', ())

    issues = check_tool_stack_drift._collect_default_constant_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack_defaults.py: '
        "ALPHA_COMPOSE_REL='tools/alpha/docker-compose.alpha.yml' is not declared in "
        '.config/tooling/repo/tool_stack_registry.toml'
    ]


def test_run_emits_failure_report_when_tool_stack_drift_is_detected(monkeypatch, tmp_path: Path):
    reports = []
    args = SimpleNamespace(paths=[], changed_only=False, base=None, head=None)
    offenders = ['scripts/demo.py:1 contains hard-coded autonomy runtime image']

    monkeypatch.setattr(check_tool_stack_drift, '_resolve_scan_paths', lambda root, args: [])
    monkeypatch.setattr(check_tool_stack_drift, '_compiled_literal_patterns', lambda root: ((), ()))
    monkeypatch.setattr(check_tool_stack_drift, '_collect_registry_issues', lambda root: offenders)
    monkeypatch.setattr(check_tool_stack_drift, '_collect_default_constant_issues', lambda root: [])
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = check_tool_stack_drift._run(args, root=tmp_path)  # noqa: SLF001

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'Tool-stack drift',
                issues=offenders,
                hint=(
                    'import tool-stack defaults from di_effect_tooling.repo.tool_stack_defaults or '
                    'read them via di_effect_tooling.repo.print_tool_stack_default; keep '
                    '.config/tooling/repo/tool_stack_registry.toml aligned with tools/.'
                ),
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': ANY,
                'report_sections': ANY,
            },
        )
    ]


def test_run_emits_success_when_tool_stack_drift_is_clean(monkeypatch, tmp_path: Path):
    messages = []
    args = SimpleNamespace(paths=[], changed_only=False, base=None, head=None)

    monkeypatch.setattr(check_tool_stack_drift, '_resolve_scan_paths', lambda root, args: [])
    monkeypatch.setattr(check_tool_stack_drift, '_compiled_literal_patterns', lambda root: ((), ()))
    monkeypatch.setattr(check_tool_stack_drift, '_collect_registry_issues', lambda root: [])
    monkeypatch.setattr(check_tool_stack_drift, '_collect_default_constant_issues', lambda root: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_tool_stack_drift._run(args, root=tmp_path)  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['Tool-stack drift passed.']


def test_main_emits_error_when_tool_stack_drift_runtime_fails(monkeypatch, tmp_path: Path):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    monkeypatch.setattr(reporting_module, 'emit_line', _capture)
    monkeypatch.setattr(
        check_tool_stack_drift,
        '_parse_args',
        lambda argv: SimpleNamespace(paths=[], changed_only=False, base=None, head=None),
    )
    monkeypatch.setattr(check_tool_stack_drift, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_tool_stack_drift,
        '_run',
        lambda args, root: (_ for _ in ()).throw(RuntimeError('registry unavailable')),
    )

    exit_code = check_tool_stack_drift.main([])

    assert exit_code == 2
    assert messages == ['Tool-stack drift error: registry unavailable.']

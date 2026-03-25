"""Tests for scripts.checks.check_tool_stack_drift."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Tuple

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
) -> ToolStackRegistryEntry:
    return ToolStackRegistryEntry(
        name=name,
        area=area,
        tier=tier,
        proof_lane=proof_lane,
        default_enabled=default_enabled,
        readme=readme,
        compose=compose,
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
    monkeypatch.setattr(
        check_tool_stack_drift,
        'TOOL_STACK_REGISTRY',
        (_entry('alpha', readme='tools/alpha/README.md'),),
    )
    monkeypatch.setattr(check_tool_stack_drift, 'REGISTRY_CANONICAL_COMPOSES', {})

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
        (_entry('alpha'),),
    )
    monkeypatch.setattr(check_tool_stack_drift, 'REGISTRY_CANONICAL_COMPOSES', {})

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
            ),
        ),
    )
    monkeypatch.setattr(check_tool_stack_drift, 'REGISTRY_CANONICAL_COMPOSES', {})

    issues = check_tool_stack_drift._collect_registry_issues(tmp_path)  # noqa: SLF001

    assert (
        '.config/tooling/repo/tool_stack_registry.toml: exploratory stack `alpha` '
        'must not be default_enabled'
    ) in issues
    assert (
        '.config/tooling/repo/tool_stack_registry.toml: exploratory stack `alpha` '
        'must use proof_lane `manual`'
    ) in issues

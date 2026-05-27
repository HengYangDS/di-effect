"""Tests for release preparation orchestration."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.release.prepare as module
import di_effect_tooling.repo.package.release_history as release_history_module
from di_effect_stdlib.io.text import write_text
from tests._namespace import TestNamespace
from tests._toml import write_toml_text_file
from tests._tooling_command_kernel_support import assert_main_delegates_to_run_app
from tests._tooling_command_kernel_support import assert_run_prepares_cli_args_before_dispatch
from tests._tooling_reporting_support import capture_emit_lines

# ============================================================================
# Private Helpers
# ============================================================================


def _write_release_repo(
    tmp_path: Path,
    *,
    version: str = '0.3.1',
    include_release_section: bool = True,
    include_readme_example: bool = True,
    existing_release_notes: bool = False,
) -> None:
    """Materialize the minimum release-doc surfaces needed by prepare dry-runs."""
    write_toml_text_file(
        tmp_path / 'pyproject.toml',
        '\n'.join(
            [
                '[tool.di_effect.dev_requirements]',
                'base = []',
                '',
                '[tool.di_effect.dev_requirements.markers]',
                '"python_version >= \'3.9\'" = ["build>=1.2"]',
                '',
            ]
        ),
    )
    release_root = tmp_path / 'docs' / 'operations' / 'release'
    release_root.mkdir(parents=True, exist_ok=True)
    policy_path = tmp_path / '.config' / 'tooling' / 'repo' / 'package_data_layout.toml'
    policy_path.parent.mkdir(parents=True, exist_ok=True)
    write_toml_text_file(
        policy_path,
        '\n'.join(
            [
                '[meta]',
                'version = 1',
                'owner = "architecture-committee"',
                'updated = "2026-04-18"',
                '',
                '[layout]',
                'packages_root = "packages"',
                'pkgdata_dir = "pkgdata"',
                'package_typed_marker = "py.typed"',
                'ignored_dir_names = ["__pycache__"]',
                'disallowed_storage_dirs = ["resources", "assets", "data", "templates", "fixtures"]',
                'python_module_suffixes = [".py", ".pyi"]',
                'forbidden_root_files = ["CHANGELOG.md"]',
                '',
            ]
        ),
    )

    changelog_lines = [
        '# Changelog',
        '',
        '## [Unreleased]',
        '',
        f'### {release_history_module.PACKAGE_RELEASE_HISTORY_SUMMARY_HEADING}',
        '',
        '- [di-effect-core](packages/di-effect-core/README.md)',
        '',
    ]
    if include_release_section:
        changelog_lines.extend(
            [
                f'## [{version}] - 2026-04-18',
                '',
                f'### {release_history_module.PACKAGE_RELEASE_HISTORY_SUMMARY_HEADING}',
                '',
                '- [di-effect-core](packages/di-effect-core/README.md): runtime reset',
                '',
            ]
        )
    write_text(
        tmp_path / release_history_module.PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH,
        '\n'.join(changelog_lines),
        encoding='utf-8',
    )

    readme_lines = ['# Release Hub', '']
    if include_readme_example:
        readme_lines.extend(
            release_history_module.render_release_history_hub_current_example_lines('0.3.0')
        )
    write_text(release_root / 'README.md', '\n'.join(readme_lines) + '\n', encoding='utf-8')

    packages_readme = tmp_path / 'packages' / 'README.md'
    packages_readme.parent.mkdir(parents=True, exist_ok=True)
    write_text(
        packages_readme,
        '\n'.join(
            [
                '# Packages',
                '',
                *release_history_module.render_packages_root_guidance_lines(),
                '',
            ]
        ),
        encoding='utf-8',
    )

    if existing_release_notes:
        write_text(
            release_root / f'release-notes-v{version}.md',
            '# Existing release notes\n',
            encoding='utf-8',
        )


# ============================================================================
# Tests
# ============================================================================


def test_build_steps_use_canonical_release_sequence() -> None:
    steps = module._build_steps(  # noqa: SLF001
        TestNamespace(
            release_date='2026-04-18',
            last_updated='2026-04-18',
            status='Active',
            merge_commit='abc123',
            force=True,
            refresh_docos=False,
            scaffold=True,
            build=True,
            contract=True,
            markdown_lint=True,
        ),
        version='0.3.1',
    )

    assert steps == [
        {
            'label': 'Scaffold release notes',
            'command': module.build_required_command_plane_module_command(
                'di_effect_tooling.docs.release.scaffold',
                '0.3.1',
                '--release-date',
                '2026-04-18',
                '--last-updated',
                '2026-04-18',
                '--status',
                'Active',
                '--merge-commit',
                'abc123',
                '--force',
                '--no-refresh-docos',
                python_executable=module.sys.executable,
                bootstrap_safe=True,
            ),
        },
        {
            'label': 'Build canonical package artifacts',
            'command': module.build_required_command_plane_tool_command(
                'repo.package.build',
                python_executable=module.sys.executable,
            ),
        },
        {
            'label': 'Check release deployment contract',
            'command': module.build_required_command_plane_tool_command(
                'repo.package.deployment-contract',
                python_executable=module.sys.executable,
            ),
        },
        {
            'label': 'Lint release markdown surfaces',
            'command': module.build_required_command_plane_tool_command(
                'docs.check.quality',
                'markdown-lint',
                '--cache',
                release_history_module.PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH,
                release_history_module.PACKAGE_RELEASE_HISTORY_HUB_PATH,
                'docs/operations/release/release-notes-v0.3.1.md',
                python_executable=module.sys.executable,
            ),
        },
    ]


def test_run_dry_run_emits_command_plan(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _write_release_repo(tmp_path)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            version='v0.3.1',
            release_date=None,
            last_updated=None,
            status='Draft',
            merge_commit='TBD',
            force=False,
            refresh_docos=True,
            scaffold=True,
            build=True,
            contract=True,
            markdown_lint=True,
            dry_run=True,
        )
    )

    assert code == 0
    assert messages == [
        'DRY RUN: release preparation plan for v0.3.1',
        '- Scaffold release notes: {}'.format(
            module._format_display_command(  # noqa: SLF001
                module.build_required_command_plane_module_command(
                    'di_effect_tooling.docs.release.scaffold',
                    '0.3.1',
                    '--status',
                    'Draft',
                    '--merge-commit',
                    'TBD',
                    python_executable=module.sys.executable,
                    bootstrap_safe=True,
                )
            )
        ),
        '- Build canonical package artifacts: {}'.format(
            module._format_display_command(  # noqa: SLF001
                module.build_required_command_plane_tool_command(
                    'repo.package.build',
                    python_executable=module.sys.executable,
                )
            )
        ),
        '- Check release deployment contract: {}'.format(
            module._format_display_command(  # noqa: SLF001
                module.build_required_command_plane_tool_command(
                    'repo.package.deployment-contract',
                    python_executable=module.sys.executable,
                )
            )
        ),
        '- Lint release markdown surfaces: {}'.format(
            module._format_display_command(  # noqa: SLF001
                module.build_required_command_plane_tool_command(
                    'docs.check.quality',
                    'markdown-lint',
                    '--cache',
                    release_history_module.PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH,
                    release_history_module.PACKAGE_RELEASE_HISTORY_HUB_PATH,
                    'docs/operations/release/release-notes-v0.3.1.md',
                    python_executable=module.sys.executable,
                )
            )
        ),
        'Draft release notes: docs/operations/release/release-notes-v0.3.1.md',
    ]


def test_run_dry_run_fails_when_release_section_is_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _write_release_repo(tmp_path, include_release_section=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            version='0.3.1',
            release_date=None,
            last_updated=None,
            status='Draft',
            merge_commit='TBD',
            force=False,
            refresh_docos=True,
            scaffold=True,
            build=True,
            contract=True,
            markdown_lint=True,
            dry_run=True,
        )
    )

    assert code == 2
    assert messages == [
        f'changelog release section is missing for version 0.3.1: {release_history_module.PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH}'
    ]


def test_run_dry_run_fails_when_release_notes_file_exists_without_force(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _write_release_repo(tmp_path, existing_release_notes=True)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            version='0.3.1',
            release_date=None,
            last_updated=None,
            status='Draft',
            merge_commit='TBD',
            force=False,
            refresh_docos=True,
            scaffold=True,
            build=True,
            contract=True,
            markdown_lint=True,
            dry_run=True,
        )
    )

    assert code == 1
    assert messages == ['File already exists: docs/operations/release/release-notes-v0.3.1.md']


def test_run_dry_run_fails_when_markdown_lint_target_is_missing_without_scaffold(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _write_release_repo(tmp_path)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            version='0.3.1',
            release_date=None,
            last_updated=None,
            status='Draft',
            merge_commit='TBD',
            force=False,
            refresh_docos=True,
            scaffold=False,
            build=False,
            contract=False,
            markdown_lint=True,
            dry_run=True,
        )
    )

    assert code == 2
    assert messages == [
        'release notes file is missing for markdown lint: docs/operations/release/release-notes-v0.3.1.md'
    ]


def test_run_dry_run_fails_when_package_root_layout_contract_is_broken(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _write_release_repo(tmp_path)
    package_root = tmp_path / 'packages' / 'di-effect-core'
    package_root.mkdir(parents=True, exist_ok=True)
    write_toml_text_file(
        package_root / 'pyproject.toml',
        '\n'.join(
            [
                '[project]',
                'name = "di-effect-core"',
                'version = "0.3.1"',
                '',
            ]
        ),
    )
    write_text(
        package_root / 'README.md',
        '\n'.join(
            [
                '# di-effect-core',
                '',
                *release_history_module.render_package_root_release_history_lines(),
                '',
            ]
        ),
        encoding='utf-8',
    )
    write_text(package_root / 'CHANGELOG.md', '# Changelog\n', encoding='utf-8')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            version='0.3.1',
            release_date=None,
            last_updated=None,
            status='Draft',
            merge_commit='TBD',
            force=False,
            refresh_docos=True,
            scaffold=True,
            build=True,
            contract=True,
            markdown_lint=True,
            dry_run=True,
        )
    )

    assert code == 1
    assert messages == [
        f'packages/di-effect-core/CHANGELOG.md: package release history must live in {release_history_module.PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH}'
    ]


def test_run_dry_run_fails_when_release_version_alignment_is_broken(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _write_release_repo(tmp_path)
    package_root = tmp_path / 'packages' / 'di-effect-core'
    package_root.mkdir(parents=True, exist_ok=True)
    write_toml_text_file(
        package_root / 'pyproject.toml',
        '\n'.join(
            [
                '[project]',
                'name = "di-effect-core"',
                'version = "0.3.0"',
                '',
            ]
        ),
    )
    write_text(
        package_root / 'README.md',
        '\n'.join(
            [
                '# di-effect-core',
                '',
                *release_history_module.render_package_root_release_history_lines(),
                '',
            ]
        ),
        encoding='utf-8',
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            version='0.3.1',
            release_date=None,
            last_updated=None,
            status='Draft',
            merge_commit='TBD',
            force=False,
            refresh_docos=True,
            scaffold=True,
            build=True,
            contract=True,
            markdown_lint=True,
            dry_run=True,
        )
    )

    assert code == 1
    assert messages == [
        "packages/di-effect-core/pyproject.toml: project.version '0.3.0' does not match latest release notes version 0.3.1"
    ]


def test_run_executes_steps_and_emits_next_steps(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}

    def _fake_run_steps(steps: object, *, cwd: object, **kwargs: object) -> int:  # noqa: ANN001
        captured['steps'] = steps
        captured['cwd'] = cwd
        captured['kwargs'] = kwargs
        return 0

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'run_labeled_steps_serial', _fake_run_steps)
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            version='0.3.1',
            release_date='2026-04-18',
            last_updated='2026-04-18',
            status='Draft',
            merge_commit='abc123',
            force=False,
            refresh_docos=True,
            scaffold=True,
            build=False,
            contract=True,
            markdown_lint=False,
            dry_run=False,
        )
    )

    assert code == 0
    assert captured == {
        'steps': [
            {
                'label': 'Scaffold release notes',
                'command': module.build_required_command_plane_module_command(
                    'di_effect_tooling.docs.release.scaffold',
                    '0.3.1',
                    '--release-date',
                    '2026-04-18',
                    '--last-updated',
                    '2026-04-18',
                    '--status',
                    'Draft',
                    '--merge-commit',
                    'abc123',
                    python_executable=module.sys.executable,
                    bootstrap_safe=True,
                ),
            },
            {
                'label': 'Check release deployment contract',
                'command': module.build_required_command_plane_tool_command(
                    'repo.package.deployment-contract',
                    python_executable=module.sys.executable,
                ),
            },
        ],
        'cwd': tmp_path,
        'kwargs': {},
    }
    assert messages == [
        'Preparing local release surfaces for v0.3.1.',
        'Release preparation complete for v0.3.1.',
        'Draft release notes: docs/operations/release/release-notes-v0.3.1.md',
        'Next: complete the placeholders, create/push tag v0.3.1, and follow docs/operations/release/gitlab-release-guide.md.',
    ]


def test_run_returns_failing_step_exit_code(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: Path('/tmp/repo'))
    monkeypatch.setattr(module, 'run_labeled_steps_serial', lambda steps, *, cwd, **kwargs: 5)
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            version='0.3.1',
            release_date=None,
            last_updated=None,
            status='Draft',
            merge_commit='TBD',
            force=False,
            refresh_docos=True,
            scaffold=False,
            build=True,
            contract=False,
            markdown_lint=False,
            dry_run=False,
        )
    )

    assert code == 5
    assert messages == ['Preparing local release surfaces for v0.3.1.']


def test_run_requires_one_enabled_step() -> None:
    with pytest.raises(module.CLIError) as exc_info:
        module._run(  # noqa: SLF001
            TestNamespace(
                version='0.3.1',
                release_date=None,
                last_updated=None,
                status='Draft',
                merge_commit='TBD',
                force=False,
                refresh_docos=True,
                scaffold=False,
                build=False,
                contract=False,
                markdown_lint=False,
                dry_run=False,
            )
        )

    assert exc_info.value.exit_code == 2
    assert str(exc_info.value) == 'select at least one release preparation step'


def test_run_prepares_cli_args_before_dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_prepares_cli_args_before_dispatch(
        monkeypatch,
        module,
        run_kwargs={
            'version': '0.3.1',
            'release_date': '2026-04-18',
            'last_updated': '2026-04-18',
            'status': 'Active',
            'merge_commit': 'abc123',
            'force': True,
            'refresh_docos': False,
            'scaffold': False,
            'build': True,
            'contract': False,
            'markdown_lint': True,
            'dry_run': True,
        },
        expected_fields={
            'version': '0.3.1',
            'release_date': '2026-04-18',
            'last_updated': '2026-04-18',
            'status': 'Active',
            'merge_commit': 'abc123',
            'force': True,
            'refresh_docos': False,
            'scaffold': False,
            'build': True,
            'contract': False,
            'markdown_lint': True,
            'dry_run': True,
        },
    )


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, module)

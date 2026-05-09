"""Output-contract tests for di_effect_tooling.repo.section_governance.cli.sections."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.cli.reporting.checks.report as reporting_module
import di_effect_tooling.repo.section_governance.cli.sections as module
from di_effect_tooling.cli.reporting.presentation import render_report
from di_effect_tooling.cli.reporting.presentation import render_section
from di_effect_tooling.repo.section_governance.model.candidates import CandidateFile
from di_effect_tooling.repo.section_governance.model.policy import Policy
from di_effect_tooling.repo.section_governance.model.results import FileResult
from di_effect_tooling.repo.section_governance.model.rules import Profile
from di_effect_tooling.repo.section_governance.model.rules import RuleSet
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines

# ============================================================================
# Private Helpers
# ============================================================================


def _rules() -> RuleSet:
    return RuleSet(
        trim_trailing_whitespace=True,
        normalize_header_prefix_space=True,
        forbid_blank_between_divider_and_header=True,
        forbid_blank_between_header_and_divider=True,
        normalize_final_newline=True,
        enforce_consistent_divider_style=True,
        min_divider_length=10,
        allowed_divider_chars=('=', '-'),
    )


def _profile() -> Profile:
    return Profile(
        name='python',
        patterns=('**/*.py', '*.py'),
        files=(),
        divider_char=None,
        divider_length=None,
        min_section_blocks=0,
        required_sections=(),
        section_order=(),
        bootstrap_sections=(),
    )


def _policy() -> Policy:
    return Policy(
        include_globs=('**/*',),
        exclude_globs=(),
        markdown_suffixes=('.md',),
        rules=_rules(),
        profiles=(_profile(),),
        fallback_profile=_profile(),
    )


def _options(**overrides: object) -> module.SectionGovernanceOptions:
    payload = {
        'check': False,
        'fix': False,
        'changed_only': False,
        'base': None,
        'head': None,
        'config': 'dummy.toml',
        'exceptions': 'dummy-exceptions.toml',
        'atlas_out': None,
        'profile': (),
        'warn_only': False,
        'dry_run': False,
        'init_missing_sections': False,
        'trend_baseline': None,
        'fail_on_regression': False,
        'paths': (),
    }
    payload.update(overrides)
    return module.SectionGovernanceOptions(**payload)


def _patch_common(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    target = CandidateFile(path=tmp_path / 'demo.py', rel_path='demo.py')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'load_policy', lambda _path: _policy())
    monkeypatch.setattr(module, 'load_exceptions', lambda _path, default_path=None: ((), ()))
    monkeypatch.setattr(module, 'resolve_candidates', lambda _root, _options: ([target], False))
    monkeypatch.setattr(module, 'filter_targets', lambda candidates, _policy: list(candidates))
    monkeypatch.setattr(module, 'resolve_profile', lambda _rel, _policy, _selected: _profile())


# ============================================================================
# Tests
# ============================================================================


def test_run_emits_structured_failure_report(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = []
    _patch_common(monkeypatch, tmp_path)
    monkeypatch.setattr(
        module,
        'analyze_file',
        lambda *a, **k: FileResult(  # noqa: ANN001
            path='demo.py',
            profile='python',
            section_blocks=1,
            issues=('3: trailing whitespace',),
        ),
    )
    monkeypatch.setattr(
        module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )

    exit_code = module._run(_options())  # noqa: SLF001

    assert exit_code == 1
    assert reports == [
        (
            render_report(
                'Section governance',
                [
                    render_section(
                        'Summary',
                        rows=[
                            ('Status', 'failed'),
                            ('Files', 1),
                            ('Sectioned files', 1),
                            ('Violating files', 1),
                            ('Issues', 1),
                            ('Suppressed issues', 0),
                            ('Updated files', 0),
                            ('Would update files', 0),
                        ],
                    ),
                    render_section(
                        'Violations',
                        bullets=['demo.py:3: trailing whitespace'],
                    ),
                ],
            ),
            {'level': 'error'},
        )
    ]


def test_run_emits_warn_only_report(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    reports = []
    _patch_common(monkeypatch, tmp_path)
    monkeypatch.setattr(
        module,
        'load_exceptions',
        lambda _path, default_path=None: ((), ('missing exception registry: custom.toml',)),
    )
    monkeypatch.setattr(
        module,
        'analyze_file',
        lambda *a, **k: FileResult(  # noqa: ANN001
            path='demo.py',
            profile='python',
            section_blocks=1,
            issues=('3: trailing whitespace',),
        ),
    )
    monkeypatch.setattr(
        module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )

    exit_code = module._run(_options(warn_only=True))  # noqa: SLF001

    assert exit_code == 0
    assert reports == [
        (
            render_report(
                'Section governance',
                [
                    render_section(
                        'Summary',
                        rows=[
                            ('Status', 'warning'),
                            ('Files', 1),
                            ('Sectioned files', 1),
                            ('Violating files', 1),
                            ('Issues', 2),
                            ('Suppressed issues', 0),
                            ('Updated files', 0),
                            ('Would update files', 0),
                        ],
                    ),
                    render_section(
                        'Warnings',
                        bullets=['demo.py:3: trailing whitespace'],
                    ),
                    render_section(
                        'Exception registry issues',
                        bullets=['missing exception registry: custom.toml'],
                    ),
                ],
            ),
            {'level': 'warning'},
        )
    ]


def test_run_emits_exclusive_profile_issue_section(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = []
    _patch_common(monkeypatch, tmp_path)
    monkeypatch.setattr(
        module,
        'collect_exclusive_profile_issues',
        lambda _rels, _policy, _selected: [
            'demo.py: expected section-governance profile "special" but resolved "python"'
        ],
    )
    monkeypatch.setattr(
        module,
        'analyze_file',
        lambda *a, **k: FileResult(  # noqa: ANN001
            path='demo.py',
            profile='python',
            section_blocks=1,
            issues=(),
        ),
    )
    monkeypatch.setattr(
        module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )

    exit_code = module._run(_options())  # noqa: SLF001

    assert exit_code == 1
    assert reports == [
        (
            render_report(
                'Section governance',
                [
                    render_section(
                        'Summary',
                        rows=[
                            ('Status', 'failed'),
                            ('Files', 1),
                            ('Sectioned files', 1),
                            ('Violating files', 0),
                            ('Issues', 1),
                            ('Suppressed issues', 0),
                            ('Updated files', 0),
                            ('Would update files', 0),
                        ],
                    ),
                    render_section(
                        'Exclusive profile issues',
                        bullets=[
                            (
                                'demo.py: expected section-governance profile "special" '
                                'but resolved "python"'
                            )
                        ],
                    ),
                ],
            ),
            {'level': 'error'},
        )
    ]


def test_run_emits_dry_run_report_and_success(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = []
    _patch_common(monkeypatch, tmp_path)
    monkeypatch.setattr(
        module,
        'analyze_file',
        lambda *a, **k: FileResult(  # noqa: ANN001
            path='demo.py',
            profile='python',
            section_blocks=1,
            issues=(),
            would_update=True,
        ),
    )
    monkeypatch.setattr(
        module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )
    messages = capture_emit_lines(monkeypatch, reporting_module)

    exit_code = module._run(_options(fix=True, dry_run=True))  # noqa: SLF001

    assert exit_code == 0
    assert reports == [
        (
            render_report(
                'Section governance',
                [
                    render_section(
                        'Summary',
                        rows=[
                            ('Status', 'passed'),
                            ('Files', 1),
                            ('Sectioned files', 1),
                            ('Violating files', 0),
                            ('Issues', 0),
                            ('Suppressed issues', 0),
                            ('Updated files', 0),
                            ('Would update files', 1),
                        ],
                    ),
                    render_section(
                        'Changes',
                        bullets=['would update: demo.py'],
                    ),
                ],
            ),
            {},
        )
    ]
    assert messages == ['Section governance passed: dry-run; 1 file(s) would update.']

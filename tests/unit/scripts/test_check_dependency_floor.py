"""Tests for scripts.checks.check_dependency_floor."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_dependency_floor as module

# ============================================================================
# Tests
# ============================================================================


def test_main_emits_skip_when_no_requirement_files(monkeypatch, tmp_path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_iter_requirement_files', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Dependency floor skipped: no requirement files found.']


def test_main_emits_success_with_validated_file_count(monkeypatch, tmp_path):
    messages = []
    req_file = tmp_path / '.config' / 'requirements' / 'requirements-dev.txt'
    req_file.parent.mkdir(parents=True, exist_ok=True)
    req_file.write_text('requests>=2.32\n', encoding='utf-8')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_iter_requirement_files', lambda _root: [req_file])  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_iter_requirements',
        lambda _path: ['requests>=2.32'],
    )  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Dependency floor passed: validated 1 requirement file(s).']


def test_main_emits_failure_report_for_invalid_and_unpinned_entries(monkeypatch, tmp_path):
    reports = []
    req_file = tmp_path / '.config' / 'requirements' / 'requirements-dev.txt'
    req_file.parent.mkdir(parents=True, exist_ok=True)
    req_file.write_text('placeholder\n', encoding='utf-8')

    class _FakeSpecifier:
        def __init__(self, operator):
            self.operator = operator

    class _FakeRequirement:
        def __init__(self, *, url='', operators=()):
            self.url = url
            self.specifier = [_FakeSpecifier(operator) for operator in operators]

    def _fake_requirement(value):  # noqa: ANN001
        if value == 'invalid-entry':
            raise module.InvalidRequirement('bad requirement')
        if value == 'unpinned-entry':
            return _FakeRequirement()
        return _FakeRequirement(operators=('>=',))

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_iter_requirement_files', lambda _root: [req_file])  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_iter_requirements',
        lambda _path: ['invalid-entry', 'unpinned-entry', 'pinned-entry'],
    )  # noqa: SLF001
    monkeypatch.setattr(module, 'Requirement', _fake_requirement)  # noqa: SLF001
    monkeypatch.setattr(
        module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )  # noqa: SLF001

    exit_code = module.main()

    assert exit_code == 1
    assert reports == [
        (
            module._render_failure_report(  # noqa: SLF001
                files_scanned=1,
                invalid_requirements=['.config/requirements/requirements-dev.txt: invalid-entry'],
                missing_min_versions=['.config/requirements/requirements-dev.txt: unpinned-entry'],
            ),
            {
                'level': 'error',
                'report_type': 'dependency_floor',
                'report_title': 'Dependency floor',
                'report_sections': module._failure_report_sections(  # noqa: SLF001
                    files_scanned=1,
                    invalid_requirements=[
                        '.config/requirements/requirements-dev.txt: invalid-entry'
                    ],
                    missing_min_versions=[
                        '.config/requirements/requirements-dev.txt: unpinned-entry'
                    ],
                ),
            },
        )
    ]

"""Tests for scripts.checks.check_package_import_contracts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from di_effect_tooling.repo.package_catalog import PackageRecord
from scripts.checks import check_package_import_contracts as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


def _seed_package(
    tmp_path: Path, package_name: str, source_text: str, dependencies: str = ''
) -> Path:
    package_dir = tmp_path / 'packages' / package_name
    _write(
        package_dir / 'pyproject.toml',
        '\n'.join(
            [
                '[project]',
                f'name = "{package_name}"',
                'version = "0.1.0"',
                'dependencies = [' + dependencies + ']',
            ]
        )
        + '\n',
    )
    module_name = package_name.replace('di-effect-', 'di_effect_').replace('-', '_')
    _write(package_dir / 'src' / module_name / '__init__.py', source_text)
    return package_dir


def _package_record(package_dir: Path, package_name: str, **project_fields) -> PackageRecord:
    project = {'name': package_name, **project_fields}
    return PackageRecord(
        name=package_name,
        directory=package_dir,
        pyproject_path=package_dir / 'pyproject.toml',
        project=project,
        data={'project': project},
    )


def _load_package_record(tmp_path: Path, package_name: str) -> PackageRecord:
    records = module.collect_package_records_or_raise(root=tmp_path)
    for package in records:
        if package.name == package_name:
            return package
    message = 'missing package record: {0}'.format(package_name)
    raise AssertionError(message)


# ============================================================================
# Tests
# ============================================================================


def test_package_import_contract_report_flags_missing_and_unexpected_imports(
    tmp_path: Path, monkeypatch
):
    _seed_package(
        tmp_path,
        'di-effect-core',
        'import di_effect_data\n',
        '',
    )
    package = _load_package_record(tmp_path, 'di-effect-core')
    monkeypatch.setattr(
        module, '_ALLOWED_INTERNAL_DEPENDENCIES', {'di-effect-core': {'di-effect-compat'}}
    )

    package_name, missing, unexpected, unused, missing_contract = (
        module._package_import_contract_report(package)
    )  # noqa: SLF001

    assert package_name == 'di-effect-core'
    assert missing == ['di-effect-data']
    assert unexpected == ['di-effect-data']
    assert unused == []
    assert missing_contract is False


def test_package_import_contract_report_tracks_unused_declared_internal_deps(
    tmp_path: Path, monkeypatch
):
    _seed_package(
        tmp_path,
        'di-effect-cli',
        'print("ok")\n',
        '"di-effect-tooling"',
    )
    package = _load_package_record(tmp_path, 'di-effect-cli')
    monkeypatch.setattr(
        module, '_ALLOWED_INTERNAL_DEPENDENCIES', {'di-effect-cli': {'di-effect-tooling'}}
    )

    package_name, missing, unexpected, unused, missing_contract = (
        module._package_import_contract_report(package)
    )  # noqa: SLF001

    assert package_name == 'di-effect-cli'
    assert missing == []
    assert unexpected == []
    assert unused == ['di-effect-tooling']
    assert missing_contract is False


def test_package_import_contract_report_detects_missing_assembly_contract(
    tmp_path: Path, monkeypatch
):
    _seed_package(
        tmp_path,
        'di-effect-cli',
        'import di_effect_tooling\n',
        '"di-effect-tooling"',
    )
    package = _load_package_record(tmp_path, 'di-effect-cli')
    monkeypatch.setattr(module, '_ALLOWED_INTERNAL_DEPENDENCIES', {})

    package_name, missing, unexpected, unused, missing_contract = (
        module._package_import_contract_report(package)
    )  # noqa: SLF001

    assert package_name == 'di-effect-cli'
    assert missing == []
    assert unexpected == []
    assert unused == []
    assert missing_contract is True


def test_collect_imports_from_text_skips_ast_without_import_statements(monkeypatch):
    def _fail_parse(*args, **kwargs):  # noqa: ANN001
        raise AssertionError('ast.parse should not run without import statements')

    monkeypatch.setattr(module.ast, 'parse', _fail_parse)  # noqa: SLF001

    imported = module._collect_imports_from_text(  # noqa: SLF001
        "value = optional('di-effect-data')\n",
        module._OPTIONAL_INTERNAL_DEP_PATTERN,  # noqa: SLF001
    )

    assert imported == {'di-effect-data'}


def test_collect_internal_imports_skips_irrelevant_source_without_ast_parse(
    tmp_path: Path,
    monkeypatch,
):
    src_dir = tmp_path / 'src'
    _write(src_dir / 'demo.py', 'from pathlib import Path\nVALUE = Path.cwd()\n')

    def _fail_parse(*args, **kwargs):  # noqa: ANN001
        raise AssertionError('ast.parse should not run for irrelevant source')

    monkeypatch.setattr(module.ast, 'parse', _fail_parse)  # noqa: SLF001

    imported = module._collect_internal_imports(src_dir)  # noqa: SLF001

    assert imported == set()


def test_resolve_package_records_maps_source_and_pyproject_paths_to_one_package(tmp_path: Path):
    package_dir = _seed_package(tmp_path, 'di-effect-cli', 'import di_effect_tooling\n')

    resolved = module._resolve_package_records(  # noqa: SLF001
        tmp_path,
        [
            'packages/di-effect-cli/pyproject.toml',
            'packages/di-effect-cli/src/di_effect_cli/__init__.py',
        ],
    )

    assert [package.directory for package in resolved] == [package_dir]


def test_main_scopes_to_requested_package_paths(monkeypatch, tmp_path: Path):
    package_dir = _seed_package(tmp_path, 'di-effect-cli', 'import di_effect_tooling\n')
    _seed_package(tmp_path, 'di-effect-core', 'import di_effect_data\n')
    calls = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_package_import_contract_report',
        lambda candidate, root=None: (  # noqa: ARG005
            calls.append(candidate),
            ('di-effect-cli', [], [], [], False),
        )[1],
    )  # noqa: SLF001

    exit_code = module.main(['packages/di-effect-cli/src/di_effect_cli/__init__.py'])

    assert exit_code == 0
    assert [candidate.directory for candidate in calls] == [package_dir]


def test_main_emits_failure_report_for_missing_contract_rows(monkeypatch, tmp_path: Path):
    reports = []
    package_dir = tmp_path / 'packages' / 'di-effect-cli'

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'collect_package_records_or_raise',
        lambda *, root: [_package_record(package_dir, 'di-effect-cli')],  # noqa: ARG005
    )  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_package_import_contract_report',
        lambda _package, root=None: ('di-effect-cli', [], [], [], True),  # noqa: ARG005
    )  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main([])

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Package import contract',
        issues=['missing assembly dependency contract row: di-effect-cli'],
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Package import contract'
    assert kwargs['report_sections'][0]['title'] == 'Summary'
    assert kwargs['report_sections'][1]['title'] == 'Issues'


def test_main_emits_failure_report_for_import_contract_violations(monkeypatch, tmp_path: Path):
    reports = []
    package_dir = tmp_path / 'packages' / 'di-effect-core'

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'collect_package_records_or_raise',
        lambda *, root: [_package_record(package_dir, 'di-effect-core')],  # noqa: ARG005
    )  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_package_import_contract_report',
        lambda _package, root=None: (  # noqa: ARG005
            'di-effect-core',
            ['di-effect-data'],
            ['di-effect-data'],
            [],
            False,
        ),
    )  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main([])

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Package import contract',
        issues=[
            'di-effect-core: missing declarations: di-effect-data',
            'di-effect-core: imported packages not allowed by assembly dependency contracts: di-effect-data',
        ],
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Package import contract'
    assert kwargs['report_sections'][0]['title'] == 'Summary'
    assert kwargs['report_sections'][1]['title'] == 'Issues'


def test_main_emits_notice_and_success_for_unused_internal_deps(monkeypatch, tmp_path: Path):
    messages = []
    package_dir = tmp_path / 'packages' / 'di-effect-cli'

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'collect_package_records_or_raise',
        lambda *, root: [_package_record(package_dir, 'di-effect-cli')],  # noqa: ARG005
    )  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_package_import_contract_report',
        lambda _package, root=None: (  # noqa: ARG005
            'di-effect-cli',
            [],
            [],
            ['di-effect-tooling'],
            False,
        ),
    )  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main([])

    assert exit_code == 0
    assert messages == [
        'Package import contract notice: unused declared internal dependencies: di-effect-cli -> di-effect-tooling.',
        'Package import contract passed.',
    ]


def test_main_skips_on_cache_hit(monkeypatch, tmp_path: Path):
    package_dir = _seed_package(tmp_path, 'di-effect-cli', 'print("ok")\n')
    messages = []

    monkeypatch.setenv(module.CACHE_ENV, '1')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'load_cache_entries',
        lambda *args, **kwargs: {
            module._cache_key([package_dir]): {'fingerprint': 'abc'}  # noqa: SLF001
        },
    )
    monkeypatch.setattr(module, '_compute_fingerprint', lambda *args, **kwargs: 'abc')  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'emit_check_skip',
        lambda label, *, reason: messages.append('{0} skipped: {1}.'.format(label, reason)),
    )
    monkeypatch.setattr(
        module,
        '_package_import_contract_report',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError('_package_import_contract_report should not run on cache hit')
        ),
    )  # noqa: SLF001

    assert module.main([]) == 0
    assert messages == ['Package import contract skipped: cache hit.']


def test_main_only_caches_success(monkeypatch, tmp_path: Path):
    package_dir = _seed_package(tmp_path, 'di-effect-cli', 'print("ok")\n')
    saved = []

    monkeypatch.setenv(module.CACHE_ENV, '1')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, 'load_cache_entries', lambda *args, **kwargs: {})  # noqa: SLF001
    monkeypatch.setattr(module, '_compute_fingerprint', lambda *args, **kwargs: 'abc')  # noqa: SLF001
    monkeypatch.setattr(module, 'save_cache_entries', lambda **kwargs: saved.append(kwargs))  # noqa: SLF001
    monkeypatch.setattr(module, 'emit_check_failure_report', lambda *args, **kwargs: None)  # noqa: SLF001
    monkeypatch.setattr(module, 'emit_check_success', lambda *args, **kwargs: None)  # noqa: SLF001
    monkeypatch.setattr(module, 'emit_check_notice', lambda *args, **kwargs: None)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_package_import_contract_report',
        lambda _package, root=None: (  # noqa: ARG005
            'di-effect-cli',
            ['di-effect-data'],
            [],
            [],
            False,
        ),
    )  # noqa: SLF001

    assert module.main([]) == 1
    assert saved == []

    monkeypatch.setattr(
        module,
        '_package_import_contract_report',
        lambda _package, root=None: ('di-effect-cli', [], [], [], False),  # noqa: ARG005
    )  # noqa: SLF001

    assert module.main([]) == 0
    assert len(saved) == 1
    assert saved[0]['entries'][module._cache_key([package_dir])] == {'fingerprint': 'abc'}  # noqa: SLF001


def test_main_emits_error_when_dependency_shape_is_invalid(monkeypatch, tmp_path: Path):
    messages = []
    package_dir = tmp_path / 'packages' / 'di-effect-cli'
    _write(
        package_dir / 'pyproject.toml',
        '\n'.join(
            [
                '[project]',
                'name = "di-effect-cli"',
                'version = "0.1.0"',
                'dependencies = "di-effect-tooling"',
            ]
        )
        + '\n',
    )
    _write(package_dir / 'src' / 'di_effect_cli' / '__init__.py', 'print("ok")\n')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001

    def _capture(message, **kwargs):  # noqa: ARG001
        messages.append(message)

    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    exit_code = module.main([])

    assert exit_code == 2
    assert messages == [
        'Package import contract error: Invalid dependencies in '
        'packages/di-effect-cli/pyproject.toml.'
    ]

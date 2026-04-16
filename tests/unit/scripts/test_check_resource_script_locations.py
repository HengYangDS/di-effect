"""Tests for scripts.checks.check_resource_script_locations."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_resource_script_locations as module
from tests._json import write_json_mapping_file

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')
    return path


def _orders_script_path(name: str) -> str:
    return ''.join(
        (
            'sql/',
            'common/',
            'examples/',
            'orders/',
            name,
            '.sql',
        )
    )


def _orders_uri(*parts: str) -> str:
    return ''.join(
        (
            'res://',
            'di-effect',
            '/examples/',
            'sql/',
            'common/',
            'examples/',
            'orders/',
            *parts,
        )
    )


def _write_registry(root: Path) -> Path:
    registry_path = root / module.RESOURCE_SCRIPT_REGISTRY_PATH
    registry_path.parent.mkdir(parents=True, exist_ok=True)
    write_json_mapping_file(
        registry_path,
        {
            'resources': [
                {
                    'uri': _orders_uri('orders_extract', '@v1'),
                    'cid': 'sha256:orders-extract',
                    'type': 'sql',
                    'pack': 'examples',
                    'path': _orders_script_path('orders_extract'),
                    'version': 'v1',
                    'dialect': 'common',
                }
            ]
        },
        indent=None,
    )
    return registry_path


# ============================================================================
# Tests
# ============================================================================


def test_main_emits_error_when_resource_registry_is_missing(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module, 'emit_line', lambda message, **_kwargs: messages.append(message)
    )

    exit_code = module.main()

    assert exit_code == 1
    assert messages == [
        'Resource script location error: resource registry not found: resources/registry/resources.json.'
    ]


def test_main_emits_failure_report_for_script_placement_violations(
    monkeypatch,
    tmp_path: Path,
):
    reports = []
    issues = [
        'resources/outside.sql outside resources/packs (move into a resource pack)',
        'resources/packs/examples/{0} not registered in resources/registry/resources.json'.format(
            _orders_script_path('orders_missing')
        ),
    ]
    hint = (
        'move scripts into resources/packs/<pack>/... and register them in '
        'resources/registry/resources.json'
    )
    report_sections = reporting_module._check_failure_sections(  # noqa: SLF001
        issues=issues,
        hint=hint,
        issue_title='Placement issues',
    )
    _write_registry(tmp_path)
    _write(
        tmp_path
        / 'resources'
        / 'packs'
        / 'examples'
        / 'sql'
        / 'common'
        / 'examples'
        / 'orders'
        / 'orders_extract.sql',
        '-- registered\n',
    )
    _write(
        tmp_path
        / 'resources'
        / 'packs'
        / 'examples'
        / 'sql'
        / 'common'
        / 'examples'
        / 'orders'
        / 'orders_missing.sql',
        '-- missing\n',
    )
    _write(tmp_path / 'resources' / 'outside.sql', '-- outside pack\n')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main()

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'Resource script location',
                issues=issues,
                hint=hint,
                issue_title='Placement issues',
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': 'Resource script location',
                'report_sections': report_sections,
            },
        )
    ]


def test_main_emits_success_when_resource_scripts_are_registered(monkeypatch, tmp_path: Path):
    messages = []
    _write_registry(tmp_path)
    _write(
        tmp_path
        / 'resources'
        / 'packs'
        / 'examples'
        / 'sql'
        / 'common'
        / 'examples'
        / 'orders'
        / 'orders_extract.sql',
        '-- registered\n',
    )

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Resource script location passed.']


def test_main_ignores_gitlab_ci_local_transient_build_tree(monkeypatch, tmp_path: Path):
    messages = []
    _write_registry(tmp_path)
    _write(
        tmp_path
        / '.gitlab-ci-local'
        / 'builds'
        / '.docker'
        / 'resources'
        / 'packs'
        / 'examples'
        / 'sql'
        / 'common'
        / 'examples'
        / 'orders'
        / 'orders_extract.sql',
        '-- transient copy\n',
    )

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Resource script location passed.']

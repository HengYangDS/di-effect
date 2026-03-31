"""Tests for scripts.checks.check_resource_uris."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from unittest.mock import ANY

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_resource_uris as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')
    return path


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


def _write_registry(root: Path) -> Path:
    registry_path = root / module.RESOURCE_URI_REGISTRY_PATH
    registry_path.parent.mkdir(parents=True, exist_ok=True)
    registry_path.write_text(
        json.dumps(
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
            }
        ),
        encoding='utf-8',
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
        'Resource URI error: resource registry not found: resources/registry/resources.json.'
    ]


def test_main_emits_failure_report_for_invalid_resource_uris(monkeypatch, tmp_path: Path):
    reports = []
    valid_uri = _orders_uri('orders_extract', '@v1')
    missing_version_uri = _orders_uri('orders_extract')
    unknown_uri = _orders_uri('orders_unknown', '@v1')
    _write_registry(tmp_path)
    _write(
        tmp_path / 'docs' / 'guide.md',
        '\n'.join(
            [
                'Valid: {0}'.format(valid_uri),
                'Missing version: {0}'.format(missing_version_uri),
                'Unknown: {0}'.format(unknown_uri),
                '',
            ]
        ),
    )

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
                'Resource URI',
                issues=[
                    'docs/guide.md:2 missing resource uri version: {0}'.format(missing_version_uri),
                    'docs/guide.md:3 unknown resource uri: {0}'.format(unknown_uri),
                ],
                hint='use versioned canonical resource URIs declared in resources/registry/resources.json',
                issue_title='Validation issues',
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': ANY,
                'report_sections': ANY,
            },
        )
    ]


def test_main_emits_success_when_resource_uris_are_canonical(monkeypatch, tmp_path: Path):
    messages = []
    _write_registry(tmp_path)
    valid_uri = _orders_uri('orders_extract', '@v1')
    _write(
        tmp_path / 'docs' / 'guide.md',
        'Use {0}\n'.format(valid_uri),
    )

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Resource URI passed.']

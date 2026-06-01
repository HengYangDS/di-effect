"""Tests for changed-scope path projection CLI."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path

import pytest

import di_effect_tooling.process.changed_scope as process_changed_scope
import di_effect_tooling.repo.changed_scope.cli.paths as module
from di_effect_tooling.repo.runtime.changed_scope.governance_facts.payload import (
    build_governance_facts_payload,
)
from tests._namespace import TestNamespace
from tests._toml import write_toml_text_file
from tests._tooling_reporting_support import capture_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_run_prints_matching_bound_governance_scope_paths(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    messages = capture_emit_lines(monkeypatch, module)
    manifest = tmp_path / 'var/tmp/governance-facts.json'
    manifest.parent.mkdir(parents=True)
    manifest.write_text(
        _governance_payload_json(
            'docs/guide.md',
            'packages/demo/module.py',
            'openspec/specs/runtime/spec.md',
        ),
        encoding='utf-8',
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setenv('DI_EFFECT_GOVERNANCE_FACTS_MANIFEST', 'var/tmp/governance-facts.json')
    monkeypatch.setenv('DI_EFFECT_CHANGED_SCOPE_AUTHORITY', 'governance_facts')
    _clear_changed_scope_cache()

    code = module._run(  # noqa: SLF001
        TestNamespace(match_regex=r'\.(md|rst)$', require_bound=True)
    )

    assert code == 0
    assert messages == ['docs/guide.md', 'openspec/specs/runtime/spec.md']


def test_run_fails_when_required_scope_is_not_bound(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    messages = capture_emit_lines(monkeypatch, module)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    code = module._run(TestNamespace(match_regex='', require_bound=True))  # noqa: SLF001

    assert code == 2
    assert messages[0].startswith(
        'Changed scope paths failed: front-loaded governance facts are required'
    )


def test_run_rejects_invalid_match_regex(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    messages = capture_emit_lines(monkeypatch, module)
    manifest = tmp_path / 'governance-facts.json'
    manifest.write_text(_governance_payload_json('docs/guide.md'), encoding='utf-8')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setenv('DI_EFFECT_GOVERNANCE_FACTS_MANIFEST', str(manifest))
    monkeypatch.setenv('DI_EFFECT_CHANGED_SCOPE_AUTHORITY', 'governance_facts')
    _clear_changed_scope_cache()

    code = module._run(TestNamespace(match_regex='[', require_bound=True))  # noqa: SLF001

    assert code == 2
    assert messages[0].startswith('Changed scope paths failed: invalid --match-regex:')


def test_main_applies_config_defaults(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    messages = capture_emit_lines(monkeypatch, module)
    manifest = tmp_path / 'var/tmp/governance-facts.json'
    manifest.parent.mkdir(parents=True)
    manifest.write_text(
        _governance_payload_json('docs/guide.md', 'packages/demo/module.py'),
        encoding='utf-8',
    )
    config_path = tmp_path / 'tooling.toml'
    write_toml_text_file(
        config_path,
        '\n'.join(
            [
                '[tools.changed_scope_paths]',
                'match_regex = "\\\\.py$"',
                'require_bound = true',
            ]
        )
        + '\n',
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setenv('DI_EFFECT_GOVERNANCE_FACTS_MANIFEST', 'var/tmp/governance-facts.json')
    monkeypatch.setenv('DI_EFFECT_CHANGED_SCOPE_AUTHORITY', 'governance_facts')
    _clear_changed_scope_cache()

    code = module.main(
        ['--config', str(config_path), '--config-section', 'tools.changed_scope_paths']
    )

    assert code == 0
    assert messages == ['packages/demo/module.py']


def test_main_preserves_explicit_cli_options_over_config(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    messages = capture_emit_lines(monkeypatch, module)
    manifest = tmp_path / 'var/tmp/governance-facts.json'
    manifest.parent.mkdir(parents=True)
    manifest.write_text(
        _governance_payload_json('docs/guide.md', 'packages/demo/module.py'),
        encoding='utf-8',
    )
    config_path = tmp_path / 'tooling.toml'
    write_toml_text_file(
        config_path,
        '\n'.join(
            [
                '[tools.changed_scope_paths]',
                'match_regex = "\\\\.py$"',
                'require_bound = false',
            ]
        )
        + '\n',
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setenv('DI_EFFECT_GOVERNANCE_FACTS_MANIFEST', 'var/tmp/governance-facts.json')
    monkeypatch.setenv('DI_EFFECT_CHANGED_SCOPE_AUTHORITY', 'governance_facts')
    _clear_changed_scope_cache()

    code = module.main(
        [
            '--config',
            str(config_path),
            '--config-section',
            'tools.changed_scope_paths',
            '--match-regex',
            r'\.md$',
            '--require-bound',
        ]
    )

    assert code == 0
    assert messages == ['docs/guide.md']


def _governance_payload_json(*paths: str) -> str:
    return json.dumps(
        build_governance_facts_payload(
            paths=paths,
            activation_payload={},
            directive_payload={},
        ),
        sort_keys=True,
    )


def _clear_changed_scope_cache() -> None:
    process_changed_scope._GOVERNANCE_FACTS_CACHE = ('', None, None)  # noqa: SLF001

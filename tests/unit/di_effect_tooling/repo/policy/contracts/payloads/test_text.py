"""Tests for declarative text policy contract payload loading."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.policy.contracts.payloads.text import TextPayloadSpec
from di_effect_tooling.repo.policy.contracts.payloads.text import load_text_payload
from di_effect_tooling.repo.policy.contracts.payloads.text import load_text_payloads
from di_effect_tooling.repo.policy.contracts.payloads.text import loaded_text_payload_mapping

# ============================================================================
# Tests
# ============================================================================


def test_load_text_payload_reports_missing_required_source(tmp_path: Path) -> None:
    loaded, issues = load_text_payload(
        tmp_path,
        TextPayloadSpec(
            key='hook',
            required_paths=(Path('.githooks/pre-commit'),),
            optional_paths=(),
            missing_label='hook',
        ),
    )

    assert loaded.key == 'hook'
    assert loaded.contents == ()
    assert issues == ['missing hook: .githooks/pre-commit']


def test_load_text_payloads_reads_required_and_existing_optional_sources(tmp_path: Path) -> None:
    required = tmp_path / 'script.py'
    optional = tmp_path / 'helper.py'
    missing_optional = tmp_path / 'missing.py'
    required.write_text('run_docker_gate()\n', encoding='utf-8')
    optional.write_text('ensure_marker()\n', encoding='utf-8')

    loaded, issues = load_text_payloads(
        tmp_path,
        (
            TextPayloadSpec(
                key='script',
                required_paths=(Path('script.py'),),
                optional_paths=(optional, missing_optional),
                missing_label='script',
            ),
        ),
    )

    assert issues == []
    assert loaded_text_payload_mapping(loaded) == {
        'script': ('run_docker_gate()\n', 'ensure_marker()\n'),
    }

"""Tests for quality-tool inventory generation CLI."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING
from typing import Any
from typing import cast

import pytest

import di_effect_tooling.repo.quality_tool_inventory.cli.generate as generate_module
import di_effect_tooling.repo.quality_tool_inventory.runtime._side_artifacts as _side_artifacts
import di_effect_tooling.repo.quality_tool_inventory.runtime.artifacts as artifacts_module
from di_effect_core.runtime.clock.frozen import FrozenClock
from di_effect_tooling.cli.reporting.checks.result.cache import FingerprintCacheState
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

if TYPE_CHECKING:
    from collections.abc import Callable

# ============================================================================
# Tests
# ============================================================================


def test_run_supplies_generated_time_from_core_clock(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: dict[str, object] = {}
    monkeypatch.setattr(generate_module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        artifacts_module,
        'collect_reserved_output_target_issues',
        lambda *, output_json, output_md, root: [],
    )

    def _fake_payload(root: Path, *, generated_at_utc: str) -> dict[str, object]:
        captured['root'] = root
        captured['generated_at_utc'] = generated_at_utc
        return {'generated_at_utc': generated_at_utc, 'summary': {}}

    def _fake_run_fingerprint_check(**kwargs: Any) -> int:  # noqa: ANN401
        run_check = cast('Callable[[FingerprintCacheState], int]', kwargs['run_check'])
        return run_check(FingerprintCacheState(None, None, None, False))

    monkeypatch.setattr(artifacts_module, 'build_quality_tool_inventory_payload', _fake_payload)
    monkeypatch.setattr(
        artifacts_module,
        'build_quality_tool_inventory_markdown',
        lambda payload, *, root, output_md: 'inventory\n',
    )
    monkeypatch.setattr(
        artifacts_module, 'write_quality_tool_inventory_artifacts', lambda **_: None
    )
    monkeypatch.setattr(generate_module, 'run_fingerprint_check', _fake_run_fingerprint_check)

    exit_code = generate_module._run(  # noqa: SLF001
        RuntimeNamespace(
            output=Path('var/artifacts/quality-tool-inventory.test.json'),
            output_md=Path('var/artifacts/quality-tool-inventory.test.md'),
            check=False,
        ),
        clock=FrozenClock(wall_time=1_700_000_000.5, monotonic_time=7.0),
    )

    assert exit_code == 0
    assert captured == {
        'root': tmp_path,
        'generated_at_utc': '2023-11-14T22:13:20Z',
    }


def test_quality_tool_inventory_side_artifacts_remove_retired_docs_placeholders(
    tmp_path: Path,
) -> None:
    for rel in ('docs/_static/.gitkeep', 'docs/_templates/.gitkeep'):
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('', encoding='utf-8')

    assert _side_artifacts.collect_quality_tool_inventory_side_artifact_issues(tmp_path) == [
        'retired_placeholder_present:docs/_static/.gitkeep',
        'retired_placeholder_present:docs/_templates/.gitkeep',
        'retired_placeholder_dir_present:docs/_static',
        'retired_placeholder_dir_present:docs/_templates',
    ]

    _side_artifacts.normalize_quality_tool_inventory_side_artifacts(tmp_path)

    assert not (tmp_path / 'docs/_static').exists()
    assert not (tmp_path / 'docs/_templates').exists()
    assert _side_artifacts.collect_quality_tool_inventory_side_artifact_issues(tmp_path) == []

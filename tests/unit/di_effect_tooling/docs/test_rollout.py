"""Tests for ``di_effect_tooling.docs.docos.rollout.planning``."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from di_effect_tooling.docs.docos.rollout.planning import merge_rollout_defaults
from di_effect_tooling.docs.docos.rollout.planning import select_rollout_batches
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_merge_rollout_defaults_applies_repo_defaults(tmp_path: Path) -> None:
    defaults = tmp_path / '.config' / 'tooling' / 'docs' / 'docos_defaults.toml'
    defaults.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping(
        defaults,
        {
            'docos_rollout': {
                'mode': 'check',
                'from_batch': 'plan',
                'to_batch': 'quality',
                'report_root': 'var/reports/custom-docos',
                'quality_root': 'docs',
                'zone_roots': ['docs', 'rules', 'skills', 'openspec', 'tools'],
            }
        },
    )
    args = TestNamespace(
        mode=None,
        from_batch=None,
        to_batch=None,
        report_root=None,
        quality_root='',
        zone_roots=None,
    )

    merge_rollout_defaults(args, tmp_path, defaults_path='.config/tooling/docs/docos_defaults.toml')

    assert args.mode == 'check'
    assert args.from_batch == 'plan'
    assert args.to_batch == 'quality'
    assert args.report_root == 'var/reports/custom-docos'
    assert args.quality_root == 'docs'
    assert args.zone_roots == ['docs', 'rules', 'skills', 'openspec', 'tools']


def test_merge_rollout_defaults_keeps_existing_zone_roots(tmp_path: Path) -> None:
    args = TestNamespace(zone_roots=['docs', 'packages'])

    merge_rollout_defaults(args, tmp_path, defaults_path='.config/tooling/docs/missing.toml')

    assert args.zone_roots == ['docs', 'packages']


def test_select_rollout_batches_returns_inclusive_range() -> None:
    assert select_rollout_batches('plan', 'scaffold') == [
        'plan',
        'control-plane',
        'scaffold',
    ]


def test_select_rollout_batches_rejects_inverted_range() -> None:
    with pytest.raises(ValueError, match='invalid batch range'):
        select_rollout_batches('quality', 'control-plane')

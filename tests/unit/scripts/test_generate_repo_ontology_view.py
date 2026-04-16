"""Tests for scripts.generate.generate_view."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Dict

import di_effect_tooling.repo.repo_ontology.constants as repo_ontology_constants
from scripts.generate import generate_repo_ontology_view as module
from tests._json import write_json_mapping_file

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def _write_repo_meta_fixture(root: Path) -> None:
    _write(
        root / repo_ontology_constants.REPO_ASSET_KINDS_PATH,
        '\n'.join(
            [
                '[meta]',
                'version = 1',
                'owner = "architecture-committee"',
                'updated = "2026-03-26"',
                'status = "active"',
                'description = "Asset kinds."',
                '',
                '[[kind]]',
                'name = "Capability"',
                'id_prefix = "cap"',
                'default_plane = "truth"',
                'default_authority = "canonical"',
                'description = "Capability truth."',
                'canonical_roots = ["openspec/specs"]',
                '',
                '[[kind]]',
                'name = "Policy"',
                'id_prefix = "pol"',
                'default_plane = "rule"',
                'default_authority = "canonical"',
                'description = "Policies."',
                'canonical_roots = [".config/tooling/repo"]',
                '',
                '[[kind]]',
                'name = "Assembly"',
                'id_prefix = "pkg"',
                'default_plane = "realization"',
                'default_authority = "canonical"',
                'description = "Assemblies."',
                'canonical_roots = ["packages"]',
                '',
                '[[kind]]',
                'name = "GeneratedView"',
                'id_prefix = "view"',
                'default_plane = "realization"',
                'default_authority = "derived"',
                'description = "Generated views."',
                'canonical_roots = ["docs/_generated", "var/artifacts"]',
                '',
                '[[kind]]',
                'name = "ProofSet"',
                'id_prefix = "prf"',
                'default_plane = "proof"',
                'default_authority = "canonical"',
                'description = "Proof sets."',
                'canonical_roots = ["tests"]',
                '',
                '[[kind]]',
                'name = "StateStream"',
                'id_prefix = "st"',
                'default_plane = "state"',
                'default_authority = "canonical"',
                'description = "State."',
                'canonical_roots = ["var"]',
            ]
        )
        + '\n',
    )
    _write(
        root / repo_ontology_constants.REPO_RELATION_TYPES_PATH,
        '\n'.join(
            [
                '[meta]',
                'version = 1',
                'owner = "architecture-committee"',
                'updated = "2026-03-26"',
                'status = "active"',
                'description = "Relation types."',
                '',
                '[[relation]]',
                'name = "defines"',
                'description = "Defines target."',
            ]
        )
        + '\n',
    )
    _write(
        root / repo_ontology_constants.REPO_SURFACE_ROLES_PATH,
        '\n'.join(
            [
                '[meta]',
                'version = 1',
                'owner = "architecture-committee"',
                'updated = "2026-03-26"',
                'status = "active"',
                'description = "Surface roles."',
                '',
                '[[surface]]',
                'path = "openspec/specs"',
                'plane = "truth"',
                'role = "capability_truth"',
                'primary_asset_kind = "Capability"',
                'notes = "Truth."',
                '',
                '[[surface]]',
                'path = ".config/tooling/repo/meta"',
                'plane = "rule"',
                'role = "repo_meta_control"',
                'primary_asset_kind = "Policy"',
                'notes = "Rule."',
                '',
                '[[surface]]',
                'path = "packages"',
                'plane = "realization"',
                'role = "assemblies"',
                'primary_asset_kind = "Assembly"',
                'notes = "Assemblies."',
                '',
                '[[surface]]',
                'path = "docs/_generated"',
                'plane = "realization"',
                'role = "generated_views"',
                'primary_asset_kind = "GeneratedView"',
                'notes = "Generated docs."',
                '',
                '[[surface]]',
                'path = "tests"',
                'plane = "proof"',
                'role = "proof_sets"',
                'primary_asset_kind = "ProofSet"',
                'notes = "Proof."',
                '',
                '[[surface]]',
                'path = "var"',
                'plane = "state"',
                'role = "runtime_state"',
                'primary_asset_kind = "StateStream"',
                'notes = "State."',
            ]
        )
        + '\n',
    )
    _write(
        root / repo_ontology_constants.REPO_PROJECTION_CONTRACTS_PATH,
        '\n'.join(
            [
                '[meta]',
                'version = 1',
                'owner = "architecture-committee"',
                'updated = "2026-03-26"',
                'status = "active"',
                'description = "Projection contracts."',
                '',
                '[[projection]]',
                'name = "architecture_views"',
                'owner = "architecture-committee"',
                'canonical_inputs = [".config/tooling/repo/meta", "openspec/specs"]',
                'outputs = ["docs/_generated", "var/artifacts"]',
                'authority = "derived"',
                'rule = "Derived views only."',
            ]
        )
        + '\n',
    )
    _write(
        root / repo_ontology_constants.REPO_AUTHORITY_CONTRACTS_PATH,
        '\n'.join(
            [
                '[meta]',
                'version = 1',
                'owner = "architecture-committee"',
                'updated = "2026-04-01"',
                'status = "active"',
                'description = "Authority contracts."',
                '',
                '[[authority]]',
                'name = "repo_meta.principles"',
                'owner = "architecture-committee"',
                'owner_path = ".config/tooling/repo/meta/principles.toml"',
                'realization_paths = []',
                'derived_paths = ["docs/_generated/repo_ontology_summary.md"]',
                'exception_policy = "central_registry_only"',
                'notes = "Principles authority."',
            ]
        )
        + '\n',
    )


# ============================================================================
# Tests
# ============================================================================


def test_build_payload_counts_repo_ontology_sections(tmp_path: Path) -> None:
    _write_repo_meta_fixture(tmp_path)

    payload = module._build_payload(tmp_path)  # noqa: SLF001
    summary = payload['summary']

    assert isinstance(summary, dict)
    assert summary['surface_count'] == 6
    assert summary['projection_count'] == 1
    assert summary['authority_count'] == 1

    assert payload['generator'] == 'scripts.generate.generate_repo_ontology_view'


def test_render_markdown_includes_projection_table(tmp_path: Path) -> None:
    _write_repo_meta_fixture(tmp_path)
    payload = module._build_payload(tmp_path)  # noqa: SLF001

    markdown = module._render_markdown(payload)  # noqa: SLF001

    assert '# Repo Ontology Summary' in markdown
    assert '- Generated at (UTC):' not in markdown
    assert '| `architecture_views` | `derived` |' in markdown
    assert (
        '| `repo_meta.principles` | `.config/tooling/repo/meta/principles.toml` (rule) |'
        in markdown
    )
    assert '| `defines` | Defines target. |' in markdown


def test_check_artifacts_rejects_legacy_generated_timestamp_line(tmp_path: Path) -> None:
    _write_repo_meta_fixture(tmp_path)
    payload = module._build_payload(tmp_path)  # noqa: SLF001
    markdown = module._render_markdown(payload)  # noqa: SLF001
    output_json = tmp_path / 'repo_ontology.json'
    output_md = tmp_path / 'repo_ontology.md'

    write_json_mapping_file(output_json, {}, indent=None)
    output_md.write_text(
        markdown.replace(
            '- Meta root: `.config/tooling/repo/meta`',
            '- Generated at (UTC): 2026-03-05T00:00:00+00:00\n- Meta root: `.config/tooling/repo/meta`',
        ),
        encoding='utf-8',
    )

    assert (
        module._check_artifacts(  # noqa: SLF001
            payload=payload,
            markdown=markdown,
            output_json=output_json,
            output_md=output_md,
            root=tmp_path,
        )
        == 1
    )


def test_format_markdown_output_uses_repo_profile(monkeypatch) -> None:
    root = Path('/repo')
    captured: Dict[str, object] = {}

    def _resolve(path: Path):  # noqa: ANN202
        captured['resolve'] = path
        return path / '.config/lint/markdown'

    def _format(path: Path, content: str, *, config_dir: Path):  # noqa: ANN202
        captured['path'] = path
        captured['content'] = content
        captured['config_dir'] = config_dir
        return 'formatted\n'

    monkeypatch.setattr(module, 'resolve_mdformat_config_dir', _resolve)
    monkeypatch.setattr(module, 'format_markdown', _format)

    result = module._format_markdown_output(  # noqa: SLF001
        'raw\n',
        root=root,
        output_md=Path('docs/_generated/repo_ontology_summary.md'),
    )

    assert result == 'formatted\n'
    assert captured == {
        'resolve': root,
        'path': root / 'docs/_generated/repo_ontology_summary.md',
        'content': 'raw\n',
        'config_dir': root / '.config/lint/markdown',
    }


def test_run_writes_repo_ontology_artifacts(monkeypatch, tmp_path: Path) -> None:
    _write_repo_meta_fixture(tmp_path)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'format_markdown', lambda path, content, *, config_dir: content)
    monkeypatch.setattr(
        module,
        'resolve_mdformat_config_dir',
        lambda root: root / '.config/lint/markdown',
    )

    result = module._run(  # noqa: SLF001
        SimpleNamespace(
            output=Path('var/artifacts/repo/repo_ontology.json'),
            output_md=Path('docs/_generated/repo_ontology_summary.md'),
            check=False,
        )
    )

    assert result == 0
    assert (tmp_path / 'var/artifacts/repo/repo_ontology.json').is_file()
    assert (tmp_path / 'docs/_generated/repo_ontology_summary.md').is_file()


def test_check_mode_in_ci_heals_ignored_repo_json(monkeypatch, tmp_path: Path) -> None:
    _write_repo_meta_fixture(tmp_path)
    monkeypatch.setenv('CI', '1')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'format_markdown', lambda path, content, *, config_dir: content)
    monkeypatch.setattr(
        module,
        'resolve_mdformat_config_dir',
        lambda root: root / '.config/lint/markdown',
    )

    payload = module._build_payload(tmp_path)  # noqa: SLF001
    markdown = module._render_markdown(payload)  # noqa: SLF001
    module._write_markdown_artifact(  # noqa: SLF001
        markdown=markdown,
        output_md=Path('docs/_generated/repo_ontology_summary.md'),
        root=tmp_path,
    )
    (tmp_path / 'var' / 'artifacts' / 'repo').mkdir(parents=True, exist_ok=True)
    (tmp_path / 'var' / 'artifacts' / 'repo' / 'repo_ontology.json').write_text(
        '{}\n',
        encoding='utf-8',
    )

    result = module._run(  # noqa: SLF001
        SimpleNamespace(
            output=Path('var/artifacts/repo/repo_ontology.json'),
            output_md=Path('docs/_generated/repo_ontology_summary.md'),
            check=True,
        )
    )

    assert result == 0
    assert module._normalize_json_for_compare(  # noqa: SLF001
        (tmp_path / 'var' / 'artifacts' / 'repo' / 'repo_ontology.json').read_text(encoding='utf-8')
    ) == module._normalize_json_for_compare(  # noqa: SLF001
        module.dump_json_document(payload, indent=2, sort_keys=True) + '\n'
    )

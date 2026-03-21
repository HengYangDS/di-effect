"""Tests for scripts.checks.check_spec_deltas."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

from scripts.checks import check_spec_deltas as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_extract_front_matter_keys_returns_none_without_front_matter():
    keys = module._extract_front_matter_keys('# Title\n\n## Summary\n\nx\n')  # noqa: SLF001
    assert keys is None


def test_validate_openspec_doc_requires_front_matter():
    without_front_matter = """# Change

## Summary
x
"""
    issues = module._validate_openspec_doc(  # noqa: SLF001
        'openspec/changes/active/2026-03-08-demo.md', without_front_matter
    )
    assert any('missing front matter metadata block' in item for item in issues)


def test_validate_openspec_doc_reports_missing_keys_and_sections():
    invalid = """---
id: CHG-20260308-demo
status: draft
---
# Change

## Summary
x
"""
    issues = module._validate_openspec_doc('openspec/changes/active/2026-03-08-demo.md', invalid)  # noqa: SLF001
    assert any('missing front-matter keys' in item for item in issues)
    assert any('missing required sections' in item for item in issues)


def test_main_fails_when_openspec_doc_invalid(monkeypatch, tmp_path: Path):
    _write(
        tmp_path / 'openspec/changes/active/2026-03-08-demo.md',
        """---
id: CHG-20260308-demo
status: draft
---
# Change

## Summary
x
""",
    )
    captured: List[str] = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda *_args, **_kwargs: [
            'packages/demo.py',
            'openspec/changes/active/2026-03-08-demo.md',
        ],
    )
    monkeypatch.setattr(
        module, 'SPEC_PREFIXES', ('openspec/changes/', 'openspec/specs/', 'openspec/decisions/')
    )
    monkeypatch.setattr(module, 'CODE_PREFIXES', ('packages/', 'scripts/'))
    monkeypatch.setattr(module, 'IGNORED_PREFIXES', ())
    monkeypatch.setattr(module, 'emit_line', captured.append)

    code = module.main()
    assert code == 1
    assert any('OpenSpec metadata/section validation failed.' in line for line in captured)


def test_main_passes_when_openspec_doc_valid_current_template(monkeypatch, tmp_path: Path):
    _write(
        tmp_path / 'openspec/changes/active/2026-03-08-demo.md',
        """---
id: CHG-20260308-demo
status: draft
owner: demo
date: 2026-03-08
summary: demo
links:
  spec: openspec/specs/active/0001-open-spec-process.md
ssot_refs:
  - docs/ssot/adr/ADR-0001.md
---
# Change

## Summary
x

## Why
x

## Impacted Modules
- packages/demo.py

## Spec Delta
x

## Risks
x

## Validation
x

## Rollback
x

## Migration Notes
x

## Evidence
x
""",
    )
    captured: List[str] = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda *_args, **_kwargs: [
            'packages/demo.py',
            'openspec/changes/active/2026-03-08-demo.md',
        ],
    )
    monkeypatch.setattr(
        module, 'SPEC_PREFIXES', ('openspec/changes/', 'openspec/specs/', 'openspec/decisions/')
    )
    monkeypatch.setattr(module, 'CODE_PREFIXES', ('packages/', 'scripts/'))
    monkeypatch.setattr(module, 'IGNORED_PREFIXES', ())
    monkeypatch.setattr(module, 'emit_line', captured.append)

    code = module.main()
    assert code == 0
    assert any('Spec delta detected.' in line for line in captured)


def test_main_fails_when_openspec_doc_in_legacy_root(monkeypatch, tmp_path: Path):
    _write(
        tmp_path / 'openspec/changes/2026-03-08-demo.md',
        """---
id: CHG-20260308-demo
status: draft
owner: demo
date: 2026-03-08
summary: demo
links:
  spec: openspec/specs/active/0001-open-spec-process.md
ssot_refs:
  - docs/ssot/adr/ADR-0001.md
---
# Change

## Summary
x

## Why
x

## Impacted Modules
- packages/demo.py

## Spec Delta
x

## Risks
x

## Validation
x

## Rollback
x

## Migration Notes
x

## Evidence
x
""",
    )
    captured: List[str] = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda *_args, **_kwargs: ['packages/demo.py', 'openspec/changes/2026-03-08-demo.md'],
    )
    monkeypatch.setattr(
        module, 'SPEC_PREFIXES', ('openspec/changes/', 'openspec/specs/', 'openspec/decisions/')
    )
    monkeypatch.setattr(module, 'CODE_PREFIXES', ('packages/', 'scripts/'))
    monkeypatch.setattr(module, 'IGNORED_PREFIXES', ())
    monkeypatch.setattr(module, 'emit_line', captured.append)

    code = module.main()
    assert code == 1
    assert any('OpenSpec layout validation failed.' in line for line in captured)
    assert any('invalid OpenSpec location' in line for line in captured)

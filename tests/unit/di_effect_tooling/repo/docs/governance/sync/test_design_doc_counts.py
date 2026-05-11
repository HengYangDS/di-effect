"""Tests for di_effect_tooling.repo.docs.governance.sync.design_doc_counts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.docs.governance.sync.design_doc_counts as module
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _write(path: object, lines: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    content = ''.join(f'line {index}\n' for index in range(1, lines + 1))
    path.write_text(content, encoding='utf-8')


def _write_text(path: object, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_run_uses_current_docs_layout_and_updates_architecture_overview(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    docs_root = tmp_path / 'docs'
    _write_text(docs_root / 'README.md', '# Docs\n')
    _write(docs_root / 'architecture' / 'architecture-layers.md', 3)
    _write(docs_root / 'architecture' / 'type-system.md', 4)
    _write(docs_root / 'architecture' / 'implementation-reference.md', 5)
    _write(docs_root / 'architecture' / 'lifecycle-and-diagnostics.md', 6)
    _write(docs_root / 'architecture' / 'implementation-roadmap.md', 7)
    _write(docs_root / 'adr' / 'README.md', 8)
    _write(docs_root / 'planning' / 'README.md', 9)
    _write_text(
        docs_root / 'architecture' / 'framework-overview.md',
        '\n'.join(
            [
                '# Framework Overview',
                '',
                '| Document | Scope |',
                '| --- | --- |',
                '| [Architecture Layers](architecture-layers.md) | 0 |',
                '| [Core Type System Specification](type-system.md) | 0 |',
                '| [Implementation Reference](implementation-reference.md) | 0 |',
                '| [Lifecycle and Diagnostics](lifecycle-and-diagnostics.md) | 0 |',
                '| [Implementation Roadmap](implementation-roadmap.md) | 0 |',
                '| [Architecture Decision Records (ADR)](../adr/README.md) | 0 |',
                '| [Planning Directory](../planning/README.md) | 0 |',
                '',
            ]
        ),
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    assert module._run(TestNamespace(check=True)) == 1  # noqa: SLF001
    assert module._run(TestNamespace(check=False)) == 0  # noqa: SLF001
    assert module._run(TestNamespace(check=True)) == 0  # noqa: SLF001

    content = (docs_root / 'architecture' / 'framework-overview.md').read_text(encoding='utf-8')
    assert '| [Architecture Layers](architecture-layers.md)' in content
    assert '| 3 ' in content
    assert '| [Architecture Decision Records (ADR)](../adr/README.md)' in content
    assert '| 8 ' in content
    assert '| [Planning Directory](../planning/README.md)' in content
    assert '| 9 ' in content

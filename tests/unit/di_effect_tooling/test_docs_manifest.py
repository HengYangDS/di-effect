"""Tests for di_effect_tooling.docs.manifest."""

from __future__ import annotations

import json
from pathlib import Path

from di_effect_tooling.docs.manifest import generate_agent_manifest


def _setup(tmp_path: Path) -> Path:
    meta = tmp_path / "docs" / "_meta"
    meta.mkdir(parents=True)
    (tmp_path / "rules" / "agents").mkdir(parents=True)
    (tmp_path / "rules" / "agents" / "AGENTS.md").write_text("# Agents\n", encoding="utf-8")
    (tmp_path / "skills" / "boot" / "agents").mkdir(parents=True)
    (tmp_path / "skills" / "boot" / "agents" / "openai.yaml").write_text("name: boot\n", encoding="utf-8")
    sp = meta / "stable_paths.toml"
    sp.write_text(
        '[metadata]\nversion = 1\n\n'
        '[[stable_path]]\npath = "rules/agents/AGENTS.md"\n'
        'reason = "Agent entrypoint"\nconsumers = ["all-agents"]\n\n'
        '[[stable_path]]\npath = "nonexistent.md"\n'
        'reason = "gone"\nconsumers = []\n',
        encoding="utf-8",
    )
    reg = meta / "registry.toml"
    reg.write_text(
        '[meta]\nversion = 1\n\n'
        '[[entries]]\npath = "rules/agents/AGENTS.md"\nzone = "rules"\n\n'
        '[[entries]]\npath = "skills/boot/agents/openai.yaml"\nzone = "skills"\n\n'
        '[[entries]]\npath = "docs/guide.md"\nzone = "docs"\n',
        encoding="utf-8",
    )
    return tmp_path


def test_generate_manifest_creates_file(tmp_path: Path):
    root = _setup(tmp_path)
    out = generate_agent_manifest(root)
    assert out.is_file()
    data = json.loads(out.read_text("utf-8"))
    assert data["generated"] is True


def test_manifest_stable_paths(tmp_path: Path):
    root = _setup(tmp_path)
    out = generate_agent_manifest(root)
    data = json.loads(out.read_text("utf-8"))
    assert data["stable_path_count"] == 2
    by_path = {e["path"]: e for e in data["stable_paths"]}
    assert by_path["rules/agents/AGENTS.md"]["exists"] is True
    assert by_path["nonexistent.md"]["exists"] is False


def test_manifest_machine_docs(tmp_path: Path):
    root = _setup(tmp_path)
    out = generate_agent_manifest(root)
    data = json.loads(out.read_text("utf-8"))
    assert data["machine_doc_count"] == 1
    assert data["machine_docs"][0]["path"] == "skills/boot/agents/openai.yaml"


def test_manifest_without_stable_paths_file(tmp_path: Path):
    root = _setup(tmp_path)
    (root / "docs" / "_meta" / "stable_paths.toml").unlink()
    out = generate_agent_manifest(root)
    data = json.loads(out.read_text("utf-8"))
    assert data["stable_paths"] == []

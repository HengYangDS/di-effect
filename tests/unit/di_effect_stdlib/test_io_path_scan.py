"""Tests for path scan helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_stdlib.io.path_scan as path_scan
from tests._toml import write_toml_text_file

# ============================================================================
# Tests
# ============================================================================


def test_iter_paths_by_suffix_root_scan(tmp_path: Path) -> None:
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    md_path = docs_dir / "a.md"
    md_path.write_text("ok", encoding="utf-8")
    txt_path = docs_dir / "b.txt"
    txt_path.write_text("ok", encoding="utf-8")

    skip_dir = tmp_path / "var"
    skip_dir.mkdir()
    skip_path = skip_dir / "skip.md"
    skip_path.write_text("no", encoding="utf-8")

    results = path_scan.iter_paths_by_suffix(
        tmp_path,
        suffixes=[".MD", "txt"],
        skip_roots={"var"},
    )
    assert md_path in results
    assert txt_path in results
    assert skip_path not in results


def test_iter_paths_by_suffix_paths_expand(tmp_path: Path) -> None:
    notes_dir = tmp_path / "notes"
    notes_dir.mkdir()
    note_path = notes_dir / "note.MD"
    note_path.write_text("ok", encoding="utf-8")

    results = path_scan.iter_paths_by_suffix(
        tmp_path,
        [Path("notes"), Path("notes/note.MD")],
        suffixes=["*.md"],
    )
    assert results == [note_path]


def test_iter_paths_by_suffix_filters_file(tmp_path: Path) -> None:
    readme_path = tmp_path / "readme.rst"
    readme_path.write_text("ok", encoding="utf-8")

    results = path_scan.iter_paths_by_suffix(
        tmp_path,
        [Path("readme.rst")],
        suffixes=[".md"],
    )
    assert results == []


def test_iter_repo_paths_by_suffix_uses_defaults(tmp_path: Path) -> None:
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    doc_path = docs_dir / "a.md"
    doc_path.write_text("ok", encoding="utf-8")

    skip_root = tmp_path / "var"
    skip_root.mkdir()
    skip_path = skip_root / "skip.md"
    skip_path.write_text("no", encoding="utf-8")

    gitlab_local_root = tmp_path / ".gitlab-ci-local"
    gitlab_local_root.mkdir()
    gitlab_local_path = gitlab_local_root / "skip.md"
    gitlab_local_path.write_text("no", encoding="utf-8")

    cache_dir = tmp_path / "__pycache__"
    cache_dir.mkdir()
    cache_path = cache_dir / "cache.md"
    cache_path.write_text("no", encoding="utf-8")

    pixi_dir = tmp_path / ".pixi" / "envs" / "demo"
    pixi_dir.mkdir(parents=True)
    pixi_path = pixi_dir / "ignored.md"
    pixi_path.write_text("no", encoding="utf-8")

    results = path_scan.iter_repo_paths_by_suffix(tmp_path, suffixes=[".md"])
    assert doc_path in results
    assert skip_path not in results
    assert gitlab_local_path not in results
    assert cache_path not in results
    assert pixi_path not in results

    override_results = path_scan.iter_repo_paths_by_suffix(
        tmp_path,
        suffixes=[".md"],
        skip_roots=set(),
        skip_parts=set(),
    )
    assert skip_path in override_results
    assert gitlab_local_path in override_results
    assert cache_path in override_results
    assert pixi_path in override_results


def test_iter_repo_paths_by_suffix_keeps_nested_build_and_dist_code_dirs(tmp_path: Path) -> None:
    root_build_dir = tmp_path / "build"
    root_build_dir.mkdir()
    root_build_path = root_build_dir / "generated.py"
    root_build_path.write_text("ignore = True\n", encoding="utf-8")

    root_dist_dir = tmp_path / "dist"
    root_dist_dir.mkdir()
    root_dist_path = root_dist_dir / "artifact.py"
    root_dist_path.write_text("ignore = True\n", encoding="utf-8")

    nested_build_dir = tmp_path / "packages" / "demo" / "src" / "demo" / "build"
    nested_build_dir.mkdir(parents=True)
    nested_build_path = nested_build_dir / "control.py"
    nested_build_path.write_text("VALUE = 1\n", encoding="utf-8")

    nested_dist_dir = tmp_path / "packages" / "demo" / "src" / "demo" / "dist"
    nested_dist_dir.mkdir(parents=True)
    nested_dist_path = nested_dist_dir / "control.py"
    nested_dist_path.write_text("VALUE = 2\n", encoding="utf-8")

    results = path_scan.iter_repo_paths_by_suffix(tmp_path, suffixes=[".py"])

    assert root_build_path not in results
    assert root_dist_path not in results
    assert nested_build_path in results
    assert nested_dist_path in results


def test_iter_paths_by_glob_matches_patterns(tmp_path: Path) -> None:
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    env_path = config_dir / "environment.yml"
    env_path.write_text("ok", encoding="utf-8")
    baseline_path = config_dir / "lint-baseline.json"
    baseline_path.write_text("ok", encoding="utf-8")

    results = path_scan.iter_paths_by_glob(
        tmp_path,
        ["environment.yml", "*-baseline.json"],
    )
    assert env_path in results
    assert baseline_path in results


def test_iter_paths_by_glob_skip_parts(tmp_path: Path) -> None:
    cache_dir = tmp_path / "cache" / "__pycache__"
    cache_dir.mkdir(parents=True)
    cache_path = cache_dir / "skip.py"
    cache_path.write_text("ok", encoding="utf-8")

    ok_path = tmp_path / "ok.py"
    ok_path.write_text("ok", encoding="utf-8")

    results = path_scan.iter_paths_by_glob(
        tmp_path,
        ["*.py"],
        skip_parts={"__pycache__"},
    )
    assert ok_path in results
    assert cache_path not in results


def test_iter_paths_by_glob_path_patterns(tmp_path: Path) -> None:
    root_path = tmp_path / "environment.yml"
    root_path.write_text("ok", encoding="utf-8")
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    config_path = config_dir / "environment.yml"
    config_path.write_text("ok", encoding="utf-8")

    results = path_scan.iter_paths_by_glob(
        tmp_path,
        ["config/environment.yml"],
    )
    assert config_path in results
    assert root_path not in results


def test_iter_paths_by_glob_limit(tmp_path: Path) -> None:
    first = tmp_path / "a.txt"
    first.write_text("ok", encoding="utf-8")
    second = tmp_path / "b.txt"
    second.write_text("ok", encoding="utf-8")

    results = path_scan.iter_paths_by_glob(
        tmp_path,
        ["*.txt"],
        limit=1,
    )
    assert len(results) == 1


def test_iter_paths_by_root_glob_non_recursive(tmp_path: Path) -> None:
    target = tmp_path / "state" / "scheduler" / "logs"
    target.mkdir(parents=True)
    nested = tmp_path / "nested" / "state" / "scheduler" / "logs"
    nested.mkdir(parents=True)

    results = path_scan.iter_paths_by_root_glob(
        tmp_path,
        ["state/scheduler/logs"],
        include_files=False,
    )
    assert target in results
    assert nested not in results


def test_iter_paths_by_root_glob_filters_types(tmp_path: Path) -> None:
    file_path = tmp_path / "requirements.txt"
    file_path.write_text("ok", encoding="utf-8")
    dir_path = tmp_path / "requirements-dev"
    dir_path.mkdir()

    results = path_scan.iter_paths_by_root_glob(
        tmp_path,
        ["requirements*"],
        include_dirs=False,
    )
    assert file_path in results
    assert dir_path not in results


def test_iter_paths_by_glob_empty_patterns_and_limit(tmp_path: Path) -> None:
    assert path_scan.iter_paths_by_glob(tmp_path, []) == []
    file_path = tmp_path / "a.md"
    file_path.write_text("ok", encoding="utf-8")
    assert path_scan.iter_paths_by_glob(tmp_path, ["*.md"], limit=0) == []


def test_iter_paths_by_suffix_empty(tmp_path: Path) -> None:
    assert path_scan.iter_paths_by_suffix(tmp_path, suffixes=[]) == []


def test_iter_paths_by_glob_paths_outside_root(tmp_path: Path) -> None:
    outside = tmp_path.parent / "outside.txt"
    outside.write_text("ok", encoding="utf-8")
    results = path_scan.iter_paths_by_glob(
        tmp_path,
        ["*.txt"],
        paths=[outside],
    )
    assert results == []


def test_iter_paths_by_root_glob_skip_roots_and_parts(tmp_path: Path) -> None:
    skip_root = tmp_path / "skiproot"
    skip_root.mkdir()
    (skip_root / "a.txt").write_text("skip", encoding="utf-8")

    keep_root = tmp_path / "keep"
    keep_root.mkdir()
    skip_dir = keep_root / "skip"
    skip_dir.mkdir()
    blocked_file = skip_dir / "b.txt"
    blocked_file.write_text("skip", encoding="utf-8")

    results = path_scan.iter_paths_by_root_glob(
        tmp_path,
        ["skiproot", "keep/**"],
        skip_roots={"skiproot"},
        skip_parts={"skip"},
    )
    assert skip_root not in results
    assert blocked_file not in results


def test_iter_paths_by_root_glob_requires_types(tmp_path: Path) -> None:
    target = tmp_path / "docs"
    target.mkdir()
    results = path_scan.iter_paths_by_root_glob(
        tmp_path,
        ["docs"],
        include_files=False,
        include_dirs=False,
    )
    assert results == []


def test_normalize_patterns_dedups_and_keeps_backslashes() -> None:
    patterns = path_scan._normalize_patterns(["FOO", "foo", r"bar\baz", ""])
    assert patterns == ["FOO", r"bar\baz"]


def test_normalize_suffixes_handles_globs_and_blanks() -> None:
    suffixes = path_scan._normalize_suffixes(["*.TXT", " .md", ".", "*"])
    assert suffixes == [".txt", ".md"]


def test_normalize_skip_values_strips() -> None:
    values = path_scan._normalize_skip_values({" A ", " ", "B"})
    assert values == {"a", "b"}


def test_matches_any_path_and_name_patterns() -> None:
    specs = path_scan._prepare_patterns(["config/*.yml", "*.txt"])
    assert path_scan._matches_any(Path("config/env.yml"), specs) is True
    assert path_scan._matches_any(Path("notes.txt"), specs) is True
    assert path_scan._matches_any(Path("config/env.json"), specs) is False


def test_iter_root_glob_matches_file(tmp_path: Path) -> None:
    target = tmp_path / "config.toml"
    write_toml_text_file(target, "ok")
    matches = list(path_scan._iter_root_glob_matches(tmp_path, "config.toml"))
    assert matches == [target]


def test_append_root_glob_match_filters_types(tmp_path: Path) -> None:
    file_path = tmp_path / "file.txt"
    file_path.write_text("ok", encoding="utf-8")
    dir_path = tmp_path / "folder"
    dir_path.mkdir()
    expanded = []
    seen = set()
    path_scan._append_root_glob_match(
        tmp_path,
        file_path,
        set(),
        set(),
        include_files=False,
        include_dirs=True,
        seen=seen,
        expanded=expanded,
    )
    path_scan._append_root_glob_match(
        tmp_path,
        dir_path,
        set(),
        set(),
        include_files=True,
        include_dirs=False,
        seen=seen,
        expanded=expanded,
    )
    assert expanded == []


def test_expand_paths_by_glob_skips_excluded_dir(tmp_path: Path) -> None:
    skip_dir = tmp_path / "skip"
    skip_dir.mkdir()
    (skip_dir / "a.txt").write_text("ok", encoding="utf-8")
    results = path_scan.iter_paths_by_glob(
        tmp_path,
        ["*.txt"],
        paths=[Path("skip")],
        skip_parts={"skip"},
    )
    assert results == []

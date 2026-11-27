"""Resource URI validation and read-only failure contracts."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path

import pytest

import di_effect_cli.resources.uris.check as uri_checks
from di_effect_cli.resources.governance import RESOURCE_RULES_ENV
from di_effect_cli.resources.governance import ResourceRules

# ============================================================================
# Test Data
# ============================================================================

# Isolated registry fixtures exercise production rules, not test-org exemptions.
_FIXTURE_ORG = "production"
_KNOWN_URI = f"res://{_FIXTURE_ORG}/pack/sql/duckdb/global/query@1.0.0"
_UNKNOWN_URI = f"res://{_FIXTURE_ORG}/pack/ddb/global/unknown@1.0.0"
_READ_ERROR = "selected source cannot be read"

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize("error_type", [OSError, PermissionError])
def test_uri_scan_retains_read_failures_and_other_findings(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    published_rules: ResourceRules,
    error_type: type[OSError],
) -> None:
    unreadable = tmp_path / "a.md"
    unknown = tmp_path / "z.md"
    unreadable.write_text("Selected source.\n", encoding="utf-8")
    unknown.write_text(_UNKNOWN_URI + "\n", encoding="utf-8")
    read_bytes = Path.read_bytes

    def selected_read(path: Path) -> bytes:
        if path == unreadable:
            raise error_type(_READ_ERROR)
        return read_bytes(path)

    monkeypatch.setattr(Path, "read_bytes", selected_read)

    assert uri_checks.collect_uri_scan_errors(
        tmp_path, set(), [unknown, unreadable, unknown], rules=published_rules.uris
    ) == [
        "a.md: cannot read resource URI input: selected source cannot be read",
        f"z.md:1 unknown resource uri: {_UNKNOWN_URI}",
    ]


def test_native_uri_check_fails_on_unreadable_source_without_mutation(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    published_rules: ResourceRules,
) -> None:
    registry = tmp_path / published_rules.uris.registry_path
    registry.parent.mkdir(parents=True)
    registry.write_text(json.dumps({"resources": []}) + "\n", encoding="utf-8")
    source = tmp_path / "guide.md"
    source.write_text(_KNOWN_URI + "\n", encoding="utf-8")
    before = {path: path.read_bytes() for path in (registry, source)}
    read_bytes = Path.read_bytes

    def selected_read(path: Path) -> bytes:
        if path == source:
            raise PermissionError(_READ_ERROR)
        return read_bytes(path)

    with monkeypatch.context() as context:
        context.setattr(Path, "read_bytes", selected_read)
        assert uri_checks.run_resource_uri_check(tmp_path, [Path("guide.md")]) == 1

    assert "guide.md: cannot read resource URI input:" in capsys.readouterr().out
    assert {path: path.read_bytes() for path in before} == before


@pytest.mark.parametrize(
    ("text", "issue"),
    [
        (_KNOWN_URI, ""),
        (_KNOWN_URI.replace("res://", "resource://"), ""),
        (f"Use (`{_KNOWN_URI}`).", ""),
        ("res://local/pack/ddb/global/example", ""),
        ("res://production/<pack>/ddb/global/example@<version>", ""),
        ("res://production/pack/ddb/global/example@{version}", ""),
        ("res://production/pack/ddb/global/example?version=1", ""),
        ("Ordinary prose without resource references.", ""),
        (f"res://{_FIXTURE_ORG}/pack/ddb", "invalid resource uri"),
        (_KNOWN_URI.rsplit("@", 1)[0], "missing resource uri version"),
        (_UNKNOWN_URI, "unknown resource uri"),
    ],
)
def test_uri_scan_preserves_declared_resource_and_documentation_semantics(
    tmp_path: Path, published_rules: ResourceRules, text: str, issue: str
) -> None:
    source = tmp_path / "guide.md"
    source.write_text(text + "\n", encoding="utf-8")
    before = source.read_bytes()

    errors = uri_checks.collect_uri_scan_errors(
        tmp_path, {_KNOWN_URI}, [source], rules=published_rules.uris
    )

    if issue:
        assert len(errors) == 1
        assert errors[0].startswith(f"guide.md:1 {issue}")
    else:
        assert errors == []
    assert source.read_bytes() == before


def test_uri_scan_preserves_external_text_decoding(
    tmp_path: Path, published_rules: ResourceRules
) -> None:
    source = tmp_path / "guide.md"
    payload = b"\xff " + _UNKNOWN_URI.encode("ascii") + b"\n"
    source.write_bytes(payload)

    assert uri_checks.collect_uri_scan_errors(
        tmp_path, set(), [source], rules=published_rules.uris
    ) == [f"guide.md:1 unknown resource uri: {_UNKNOWN_URI}"]
    assert source.read_bytes() == payload


def test_uri_scan_selects_supported_paths_once(
    tmp_path: Path, published_rules: ResourceRules
) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    source = docs / "guide.md"
    source.write_text(_UNKNOWN_URI + "\n", encoding="utf-8")
    ignored = docs / "ignored.txt"
    ignored.write_text(_UNKNOWN_URI + "\n", encoding="utf-8")

    assert uri_checks.collect_uri_scan_errors(
        tmp_path, set(), [docs, source, ignored], rules=published_rules.uris
    ) == [f"docs/guide.md:1 unknown resource uri: {_UNKNOWN_URI}"]


@pytest.mark.usefixtures("published_rules")
def test_native_uri_check_requires_registry(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert uri_checks.run_resource_uri_check(tmp_path) == 1
    assert "resource registry not found:" in capsys.readouterr().err
    assert list(tmp_path.iterdir()) == []


def test_native_uri_check_requires_rules(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.delenv(RESOURCE_RULES_ENV, raising=False)

    assert uri_checks.run_resource_uri_check(tmp_path) == 1
    assert "Resource URI error: resource rules " in capsys.readouterr().err
    assert list(tmp_path.iterdir()) == []


def test_native_uri_check_preserves_registered_resources(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    published_rules: ResourceRules,
) -> None:
    registry = tmp_path / published_rules.uris.registry_path
    registry.parent.mkdir(parents=True)
    record = {"uri": _KNOWN_URI, "cid": "sha256:declared", "type": "sql", "pack": "pack"}
    registry.write_text(json.dumps({"resources": [record]}) + "\n", encoding="utf-8")
    source = tmp_path / "guide.md"
    source.write_text(_KNOWN_URI.replace("res://", "resource://") + "\n", encoding="utf-8")
    before = {path: path.read_bytes() for path in (registry, source)}
    monkeypatch.setattr(
        uri_checks, "emit_issue_check_outcome", lambda *_, issues, **__: len(issues)
    )

    assert uri_checks.run_resource_uri_check(tmp_path, [source, Path("guide.md")]) == 0
    assert {path: path.read_bytes() for path in before} == before


def test_synthetic_uri_fixture_source_has_no_inventory_references(
    published_rules: ResourceRules,
) -> None:
    source = Path(__file__)

    assert (
        uri_checks.collect_uri_scan_errors(
            source.parent, set(), [source], rules=published_rules.uris
        )
        == []
    )

"""Extra coverage tests for di_effect_tooling.workflow.jsonio."""

from pathlib import Path

from di_effect_tooling.workflow.jsonio import load_json_object
from di_effect_tooling.workflow.jsonio import load_jsonl_objects
from di_effect_tooling.workflow.jsonio import utc_now_timestamp


class TestLoadJsonObject:
    def test_missing_file(self, tmp_path: Path) -> None:
        assert load_json_object(tmp_path / 'missing.json') == {}

    def test_invalid_json(self, tmp_path: Path) -> None:
        f = tmp_path / 'bad.json'
        f.write_text('{invalid', encoding='utf-8')
        assert load_json_object(f) == {}

    def test_non_dict_payload(self, tmp_path: Path) -> None:
        f = tmp_path / 'list.json'
        f.write_text('[1, 2, 3]', encoding='utf-8')
        assert load_json_object(f) == {}

    def test_valid_dict(self, tmp_path: Path) -> None:
        f = tmp_path / 'ok.json'
        f.write_text('{"key": "value"}', encoding='utf-8')
        assert load_json_object(f) == {'key': 'value'}


class TestLoadJsonlObjects:
    def test_missing_file(self, tmp_path: Path) -> None:
        assert load_jsonl_objects(tmp_path / 'missing.jsonl') == []

    def test_empty_lines_skipped(self, tmp_path: Path) -> None:
        f = tmp_path / 'data.jsonl'
        f.write_text('{"a":1}\n\n{"b":2}\n', encoding='utf-8')
        result = load_jsonl_objects(f)
        assert len(result) == 2

    def test_invalid_line_skipped(self, tmp_path: Path) -> None:
        f = tmp_path / 'data.jsonl'
        f.write_text('{"a":1}\n{bad}\n{"b":2}\n', encoding='utf-8')
        result = load_jsonl_objects(f)
        assert len(result) == 2

    def test_non_dict_line_skipped(self, tmp_path: Path) -> None:
        f = tmp_path / 'data.jsonl'
        f.write_text('{"a":1}\n[1,2]\n"string"\n', encoding='utf-8')
        result = load_jsonl_objects(f)
        assert len(result) == 1


class TestUtcNowTimestamp:
    def test_format(self) -> None:
        ts = utc_now_timestamp()
        assert ts.endswith('Z')
        assert 'T' in ts

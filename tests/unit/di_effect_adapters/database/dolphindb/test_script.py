"""Tests for DolphinDB script execution."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_adapters.database.dolphindb import script
from di_effect_adapters.database.dolphindb.script import run_dolphindb_inline
from di_effect_adapters.database.dolphindb.script import run_dolphindb_script
from tests._dolphindb_session_doubles import FakeDataFrame
from tests._dolphindb_session_doubles import FakePandasDependency
from tests._dolphindb_session_doubles import NoRunSession

# ============================================================================
# Private Helpers
# ============================================================================


class _ClientSession:
    """The client's `upload` and `run`, recorded; `fail` or `fail_undef` makes a call raise."""

    def __init__(
        self, *, result: object = None, fail: bool = False, fail_undef: bool = False
    ) -> None:
        self.calls: list[tuple[str, object]] = []
        self.result = result
        self.fail = fail
        self.fail_undef = fail_undef

    def upload(self, variables: dict[str, object]) -> None:
        self.calls.append(("upload", variables))

    def run(self, script: str) -> object:
        self.calls.append(("run", script))
        if script.startswith("undef("):
            if self.fail_undef:
                raise ConnectionError("Failed to read response header")
        elif self.fail:
            raise RuntimeError("Server Response: 'boom'")
        return self.result


def _script(tmp_path: Path, text: str = "x = 1") -> str:
    path = tmp_path / "derive.dos"
    path.write_text(text, encoding="utf-8")
    return str(path)


# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize("text", ["x = 1", "undef(`x)"])
def test_a_script_without_a_result_is_a_successful_run(tmp_path: Path, text: str) -> None:
    session = _ClientSession(result=None)

    assert run_dolphindb_script(session, _script(tmp_path, text)) is None
    assert session.calls == [("run", text)]


def test_a_script_returns_what_the_client_returns(tmp_path: Path) -> None:
    session = _ClientSession(result=2)

    assert run_dolphindb_script(session, _script(tmp_path, "1 + 1")) == 2


def test_parameters_are_uploaded_by_name_and_removed_after_the_run(tmp_path: Path) -> None:
    session = _ClientSession(result="ok")
    params = {"ddb.target.table": "orders", "mode": "append"}

    result = run_dolphindb_script(session, _script(tmp_path), params)

    assert result == "ok"
    assert session.calls == [
        ("upload", {"params": params}),
        ("run", "x = 1"),
        ("run", "undef(`params)"),
    ]


def test_row_mappings_are_uploaded_as_a_table(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(script, "_PANDAS", FakePandasDependency())
    session = _ClientSession()

    run_dolphindb_inline(session, "tableInsert(t, data)", {"mode": "append"}, data=[{"id": 1}])

    uploaded = session.calls[0][1]
    assert isinstance(uploaded, dict)
    assert uploaded["params"] == {"mode": "append"}
    assert isinstance(uploaded["data"], FakeDataFrame)
    assert uploaded["data"].rows == [{"id": 1}]
    assert session.calls[-1] == ("run", "undef(`params`data)")


def test_data_that_is_not_rows_is_uploaded_as_it_is() -> None:
    session = _ClientSession()
    data = {"id": [1, 2]}

    run_dolphindb_inline(session, "x = 1", data=data)

    assert session.calls[0] == ("upload", {"data": data})


def test_empty_parameters_are_not_uploaded() -> None:
    session = _ClientSession()

    run_dolphindb_inline(session, "x = 1", {})

    assert session.calls == [("run", "x = 1")]


def test_the_inputs_are_removed_when_the_script_fails() -> None:
    session = _ClientSession(fail=True)

    with pytest.raises(RuntimeError, match="boom"):
        run_dolphindb_inline(session, "x = 1", {"mode": "append"})

    assert session.calls == [
        ("upload", {"params": {"mode": "append"}}),
        ("run", "x = 1"),
        ("run", "undef(`params)"),
    ]


def test_a_failed_removal_does_not_hide_the_script_error() -> None:
    session = _ClientSession(fail=True, fail_undef=True)

    with pytest.raises(RuntimeError, match="boom") as raised:
        run_dolphindb_inline(session, "x = 1", {"mode": "append"})

    assert any(
        "removing the DolphinDB inputs also failed" in note for note in raised.value.__notes__
    )


def test_a_failed_removal_after_a_successful_run_is_raised() -> None:
    session = _ClientSession(result="ok", fail_undef=True)

    with pytest.raises(ConnectionError, match="response header"):
        run_dolphindb_inline(session, "x = 1", {"mode": "append"})


def test_data_without_rows_is_refused_before_any_upload() -> None:
    session = _ClientSession()

    with pytest.raises(ValueError, match="no rows"):
        run_dolphindb_inline(session, "tableInsert(t, data)", {"mode": "append"}, data=[])

    assert session.calls == []


def test_run_dolphindb_script_requires_run_handler(tmp_path: Path) -> None:
    session = NoRunSession()

    with pytest.raises(AttributeError):
        run_dolphindb_script(session, _script(tmp_path))

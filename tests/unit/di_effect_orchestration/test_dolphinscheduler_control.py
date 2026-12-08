"""Qualify DolphinScheduler publication through its public HTTP client."""

# ============================================================================
# Imports
# ============================================================================

import io
import json
from dataclasses import dataclass
from email.message import Message
from typing import Self
from urllib import error
from urllib import parse
from urllib import request

import pytest

import di_effect_orchestration.platforms.dolphinscheduler_control as module
from tests._json import parse_json_document_text

# ============================================================================
# Fixtures
# ============================================================================


@dataclass
class _Response:
    body: bytes | str

    def read(self) -> bytes | str:
        return self.body

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_args: object) -> None:
        return None


@dataclass(frozen=True)
class _Call:
    method: str
    path: str
    query: dict[str, str]
    form: dict[str, str]
    session: str | None


def _http_calls(monkeypatch: pytest.MonkeyPatch, replies: list[object]) -> list[_Call]:
    calls: list[_Call] = []
    remaining = iter(replies)

    def urlopen(req: request.Request, *, timeout: int) -> _Response:
        assert timeout == 10
        url = parse.urlsplit(req.full_url)
        assert url.scheme == "https"
        assert url.netloc == "scheduler.example.test"
        body = req.data
        assert body is None or isinstance(body, bytes)
        calls.append(
            _Call(
                method=req.get_method(),
                path=url.path,
                query=dict(parse.parse_qsl(url.query, keep_blank_values=True)),
                form=dict(parse.parse_qsl((body or b"").decode(), keep_blank_values=True)),
                session=req.get_header("Sessionid"),
            )
        )
        reply = next(remaining)
        if isinstance(reply, Exception):
            raise reply
        if isinstance(reply, _Response):
            return reply
        body = reply if isinstance(reply, (bytes, str)) else json.dumps(reply).encode()
        return _Response(body)

    monkeypatch.setattr(request, "urlopen", urlopen)
    return calls


@pytest.fixture
def definition() -> dict[str, object]:
    return {
        "name": "etl",
        "description": "Example pipeline",
        "globalParams": "[]",
        "locations": "[]",
        "timeout": 0,
        "taskRelationJson": "[]",
        "taskDefinitionJson": '[{"code":1,"name":"extract","timeout":0}]',
    }


def _register(definition: dict[str, object], *, auto_start: bool = False) -> dict[str, object]:
    return module.DolphinSchedulerControlClient(
        base_url=" https://scheduler.example.test/ ",
        username=" test-user ",
        password="fixture-only",
    ).register_definition(
        project_name=" demo ",
        project_description="A & B",
        definition=definition,
        process_name=" etl ",
        auto_start=auto_start,
    )


def _prefix(*, existing: int | None = 314) -> list[object]:
    replies: list[object] = [
        {"data": {"sessionId": "test-session"}},
        {"data": [{"name": "demo", "code": 42}]},
        {"data": {"id": 7}},
        {"data": {"code": existing}},
    ]
    if existing is None:
        replies.append({"data": {"totalList": []}})
    return replies


def _task(payload: object) -> dict[str, object]:
    assert isinstance(payload, str)
    tasks = parse_json_document_text(payload)
    assert isinstance(tasks, list)
    assert len(tasks) == 1
    task = tasks[0]
    assert isinstance(task, dict)
    return task


# ============================================================================
# Tests
# ============================================================================


def test_normalize_definition_task_defaults_projects_runtime_defaults() -> None:
    definition = {
        "name": "etl",
        "taskDefinitionJson": '[{"code":1,"name":"extract","timeout":0}]',
    }

    normalized = module.normalize_definition_task_defaults(
        definition,
        project_code=42,
        user_id=7,
    )

    task = _task(normalized["taskDefinitionJson"])
    assert task["projectCode"] == 42
    assert task["userId"] == 7
    assert task["workerGroup"] == "default"
    assert task["timeoutFlag"] == "CLOSE"
    assert task["taskExecuteType"] == "BATCH"
    assert task["taskPriority"] == "MEDIUM"


@pytest.mark.parametrize("payload", ["{}", "[1]"])
def test_normalize_definition_task_defaults_rejects_non_object_tasks(payload: str) -> None:
    with pytest.raises(TypeError, match="taskDefinitionJson"):
        module.normalize_definition_task_defaults(
            {"taskDefinitionJson": payload}, project_code=42, user_id=7
        )


def test_normalize_definition_task_defaults_preserves_explicit_values() -> None:
    task = {"projectCode": 8, "userId": 9, "timeout": 12, "taskExecuteType": "STREAM"}
    original = {"taskDefinitionJson": json.dumps([task])}
    normalized = module.normalize_definition_task_defaults(original, project_code=42, user_id=7)
    actual = _task(normalized["taskDefinitionJson"])
    assert {key: actual[key] for key in task} == task
    assert actual["timeoutFlag"] == "OPEN"
    assert original["taskDefinitionJson"] == json.dumps([task])


def test_dolphinscheduler_control_client_register_definition_runs_publish_cycle(
    monkeypatch: pytest.MonkeyPatch,
    definition: dict[str, object],
) -> None:
    params = [
        {"name": "processDefinitionCode"},
        {"name": "warning_group_id", "required": True},
        {"name": "worker_group", "required": True},
        {"name": "ignored", "required": False},
        {"required": True},
        {"name": "strategy", "required": True, "schema": {"default": "CONTINUE"}},
        {"name": "mode", "required": True, "schema": {"enum": ["SERIAL", "PARALLEL"]}},
        {"name": "count", "required": True, "schema": {"type": "integer"}},
        {"name": "enabled", "required": True, "schema": {"type": "boolean"}},
        {"name": "text", "required": True},
    ]
    replies: list[object] = [
        _Response('{"data":{"sessionId":"test-session"}}'),
        {"data": [{"name": "other", "code": 99}, {"name": "demo", "code": 0}]},
        {"data": {"code": 42}},
        {"data": {"id": 7}},
        {"data": {}},
        {"data": {"totalList": []}},
        {"data": {"code": 314}},
        {"code": 0},
        {
            "paths": {
                "/unrelated": {},
                "/executors/start-process-instance": {"post": {"parameters": params}},
            }
        },
        {"code": 0, "msg": "started"},
    ]
    calls = _http_calls(monkeypatch, replies)
    summary = _register(definition, auto_start=True)
    assert summary == {
        "definition_name": "etl",
        "project_code": 42,
        "process_code": 314,
        "start": {"code": 0, "msg": "started"},
    }
    assert calls[0].form == {"userName": "test-user", "userPassword": "fixture-only"}
    assert calls[2].method == "POST"
    assert calls[2].query == {"projectName": "demo", "description": "A & B"}
    assert all(call.session == "test-session" for call in calls[1:8])
    assert calls[6].method == "POST"
    task = _task(calls[6].form["taskDefinitionJson"])
    assert (task["projectCode"], task["userId"]) == (42, 7)
    assert calls[6].form["executionType"] == "PARALLEL"
    assert calls[7].form == {"releaseState": "ONLINE", "name": "etl"}
    assert calls[9].form == {
        "processDefinitionCode": "314",
        "warning_group_id": "0",
        "worker_group": "default",
        "strategy": "CONTINUE",
        "mode": "SERIAL",
        "count": "0",
        "enabled": "False",
        "text": "",
    }


@pytest.mark.parametrize("fallback", [False, True])
def test_register_definition_updates_existing_process(
    monkeypatch: pytest.MonkeyPatch, definition: dict[str, object], *, fallback: bool
) -> None:
    replies = _prefix(existing=None if fallback else 314)
    if fallback:
        replies[-1] = {
            "data": {
                "totalList": [
                    {"name": "other", "code": 5},
                    {"name": "etl", "code": 0},
                    {"name": "etl", "code": 314},
                ]
            }
        }
    calls = _http_calls(monkeypatch, [*replies, {"code": 0}, {"code": 0}])
    assert _register(definition)["start"] is None
    assert calls[-2].method == "PUT"
    assert calls[-2].path == "/projects/42/process-definition/314"
    if fallback:
        assert calls[4].query == {"pageNo": "1", "pageSize": "200"}


def test_register_definition_recovers_name_collision_and_offlines_released_process(
    monkeypatch: pytest.MonkeyPatch, definition: dict[str, object]
) -> None:
    replies = [
        *_prefix(existing=None),
        {"code": 10168},
        {"data": {"code": 314}},
        {"code": 50008},
        {"code": 0},
        {"code": 0},
        {"code": 0},
    ]
    calls = _http_calls(monkeypatch, replies)
    assert _register(definition)["process_code"] == 314
    assert [(call.method, call.form.get("releaseState")) for call in calls[-4:]] == [
        ("PUT", None),
        ("POST", "OFFLINE"),
        ("PUT", None),
        ("POST", "ONLINE"),
    ]


@pytest.mark.parametrize(
    "metadata",
    [
        error.URLError("fixture unavailable"),
        {},
        {"paths": {"/other": {}}},
        {"paths": {"/executors/start-process-instance": {"post": {}}}},
    ],
)
def test_register_definition_starts_with_defaults_when_metadata_is_unavailable(
    monkeypatch: pytest.MonkeyPatch, definition: dict[str, object], metadata: object
) -> None:
    calls = _http_calls(monkeypatch, [*_prefix(), {"code": 0}, {"code": 0}, metadata, {"code": 0}])
    assert _register(definition, auto_start=True)["start"] == {"code": 0}
    assert calls[-1].form == {
        "processDefinitionCode": "314",
        "failureStrategy": "CONTINUE",
        "warningType": "NONE",
        "warningGroupId": "0",
        "workerGroup": "default",
        "environmentCode": "-1",
    }


@pytest.mark.parametrize(
    ("replies", "message"),
    [
        ([{}], "login failed"),
        (["not json"], "login failed"),
        ([[1]], "login failed"),
        ([{"data": {"sessionId": "test-session"}}, {"data": []}, {}], "project create failed"),
        ([*_prefix()[:2], {}], "fetch user info failed"),
        ([*_prefix(existing=None), {"code": 1}], "process definition create failed"),
        ([*_prefix(existing=None), {"code": 10168}, {}, {}], "name exists but lookup failed"),
        ([*_prefix(), {"code": 1}], "process definition update failed"),
        ([*_prefix(), {"code": 50008}, {"code": 1}], "release failed"),
        (
            [*_prefix(), {"code": 50008}, {"code": 0}, {"code": 1}],
            "process definition update failed",
        ),
        ([*_prefix(), {"code": 0}, {"code": 1}], "release failed"),
        ([*_prefix(), {"code": 0}, {"code": 0}, {}, {"code": 1}], "start process instance failed"),
    ],
)
def test_register_definition_keeps_failure_boundaries(
    monkeypatch: pytest.MonkeyPatch,
    definition: dict[str, object],
    replies: list[object],
    message: str,
) -> None:
    calls = _http_calls(monkeypatch, replies)
    with pytest.raises(RuntimeError, match=message):
        _register(definition, auto_start=True)
    assert len(calls) == len(replies)


def test_register_definition_preserves_http_error_status(
    monkeypatch: pytest.MonkeyPatch, definition: dict[str, object]
) -> None:
    denied = error.HTTPError(
        "https://scheduler.example.test/login", 401, "denied", Message(), io.BytesIO(b"denied")
    )
    _http_calls(monkeypatch, [denied])
    with pytest.raises(RuntimeError, match="'status': 401"):
        _register(definition)
    assert denied.fp is not None
    assert denied.fp.closed


def test_register_definition_reads_lookup_http_error_body(
    monkeypatch: pytest.MonkeyPatch, definition: dict[str, object]
) -> None:
    reply = error.HTTPError(
        "https://scheduler.example.test/lookup",
        404,
        "missing",
        Message(),
        io.BytesIO(b'{"data":{"code":314},"status":404}'),
    )
    replies = _prefix()
    replies[-1] = reply
    calls = _http_calls(monkeypatch, [*replies, {"code": 0}, {"code": 0}])
    assert _register(definition)["process_code"] == 314
    assert calls[-2].method == "PUT"
    assert reply.fp is not None
    assert reply.fp.closed


@pytest.mark.parametrize("field", ["base_url", "username"])
def test_dolphinscheduler_control_client_requires_nonempty_connection_fields(field: str) -> None:
    kwargs = {
        "base_url": "https://scheduler.example.test",
        "username": "test-user",
        "password": "fixture-only",
    }
    kwargs[field] = " "
    with pytest.raises(ValueError, match=field):
        module.DolphinSchedulerControlClient(**kwargs)


def test_dolphinscheduler_control_client_rejects_missing_password_in_config() -> None:
    config = json.loads(
        '{"base_url":"https://scheduler.example.test","username":"test-user","password":null}'
    )
    with pytest.raises(ValueError, match="password is required"):
        module.DolphinSchedulerControlClient(**config)

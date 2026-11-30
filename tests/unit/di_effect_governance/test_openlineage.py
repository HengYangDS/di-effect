"""Tests for di_effect_governance.lineage.openlineage."""

# ============================================================================
# Imports
# ============================================================================

import enum
from typing import NoReturn

import pytest

import di_effect_governance.lineage.openlineage as openlineage_module
import di_effect_governance.runtime.integrations.dependencies as governance_deps
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_core.optional.dependencies import OptionalDependencyProbe
from di_effect_governance.lineage.openlineage import PRODUCER
from di_effect_governance.lineage.openlineage import emit_openlineage_event
from di_effect_governance.lineage.openlineage import openlineage_dataset
from di_effect_governance.lineage.openlineage import openlineage_namespace
from di_effect_governance.lineage.openlineage import openlineage_run_event
from di_effect_governance.runtime.integrations.registry import INTEGRATION_OPENLINEAGE
from tests._namespace import TestNamespace

# ============================================================================
# Fakes
# ============================================================================


class FakeClient:
    def __init__(self) -> None:
        self.events = []

    def emit(self, event: object) -> None:
        self.events.append(event)


class FakeOpenLineageClient(FakeClient):
    last_instance = None

    def __init__(self) -> None:
        super().__init__()
        FakeOpenLineageClient.last_instance = self


class FakeRecord:
    """Stand-in for one SDK event class: it keeps the keyword arguments it was built with."""

    def __init__(self, **fields: object) -> None:
        self.fields = fields


class FakeRunEvent(FakeRecord):
    pass


class FakeRun(FakeRecord):
    pass


class FakeJob(FakeRecord):
    pass


class FakeInputDataset(FakeRecord):
    pass


class FakeOutputDataset(FakeRecord):
    pass


class FakeRunState(enum.Enum):
    START = "START"
    COMPLETE = "COMPLETE"


class FakeEvents:
    RunEvent = FakeRunEvent
    Run = FakeRun
    Job = FakeJob
    InputDataset = FakeInputDataset
    OutputDataset = FakeOutputDataset
    RunState = FakeRunState


class FakeFacet(FakeRecord):
    pass


FAKE_FACETS = TestNamespace(
    job_type_job=TestNamespace(JobTypeJobFacet=type("JobTypeJobFacet", (FakeFacet,), {})),
    parent_run=TestNamespace(
        ParentRunFacet=type("ParentRunFacet", (FakeFacet,), {}),
        Run=type("ParentRun", (FakeFacet,), {}),
        Job=type("ParentJob", (FakeFacet,), {}),
    ),
    schema_dataset=TestNamespace(
        SchemaDatasetFacet=type("SchemaDatasetFacet", (FakeFacet,), {}),
        SchemaDatasetFacetFields=type("SchemaDatasetFacetFields", (FakeFacet,), {}),
    ),
    column_lineage_dataset=TestNamespace(
        ColumnLineageDatasetFacet=type("ColumnLineageDatasetFacet", (FakeFacet,), {}),
        Fields=type("Fields", (FakeFacet,), {}),
        InputField=type("InputField", (FakeFacet,), {}),
    ),
)


class FakeOpenLineageModule:
    OpenLineageClient = FakeOpenLineageClient
    event_v2 = FakeEvents
    facet_v2 = FAKE_FACETS


NAMESPACE = "postgres://warehouse:5432"


def _raw() -> dict[str, object]:
    return dict(openlineage_dataset(NAMESPACE, "public.raw"))


# ============================================================================
# Private Helpers
# ============================================================================


def patch_dependency(
    monkeypatch: pytest.MonkeyPatch, integration: object, optional_dependency: object
) -> None:
    dependencies = dict(governance_deps._GOVERNANCE_DEPENDENCIES)
    probe = dependencies[integration]
    dependencies[integration] = OptionalDependencyProbe(
        dependency_id=probe.dependency_id,
        distribution=probe.distribution,
        import_path=probe.import_path,
        optional_dependency=optional_dependency,
    )
    monkeypatch.setattr(governance_deps, "_GOVERNANCE_DEPENDENCIES", dependencies)


# ============================================================================
# Tests
# ============================================================================


def test_openlineage_namespace_names_the_physical_source() -> None:
    assert openlineage_namespace("Postgres", "warehouse:5432") == NAMESPACE
    assert openlineage_namespace("dolphindb", "dolphindb:8848") == "dolphindb://dolphindb:8848"
    assert openlineage_namespace("file") == "file"


def test_openlineage_namespace_needs_an_authority_outside_files() -> None:
    with pytest.raises(ValueError, match="authority"):
        openlineage_namespace("postgres")


@pytest.mark.parametrize("namespace", ["", "  "])
def test_a_dataset_without_a_namespace_is_refused_by_its_name(namespace: str) -> None:
    with pytest.raises(ValueError, match="'public.raw' has no namespace"):
        openlineage_dataset(namespace, "public.raw")


def test_the_dataset_carries_its_schema_and_column_lineage_facets() -> None:
    payload = openlineage_dataset(
        NAMESPACE,
        "public.curated",
        fields=[{"name": "id", "type": "bigint"}],
        column_lineage={"id": [(NAMESPACE, "public.raw", "id")]},
        facets={"owner": {"team": "data"}},
    )

    assert payload == {
        "namespace": NAMESPACE,
        "name": "public.curated",
        "facets": {
            "owner": {"team": "data"},
            "schema": {"fields": [{"name": "id", "type": "bigint"}]},
            "columnLineage": {
                "fields": {
                    "id": {
                        "inputFields": [
                            {"namespace": NAMESPACE, "name": "public.raw", "field": "id"}
                        ]
                    }
                }
            },
        },
    }


def test_the_run_event_names_its_producer_job_type_and_datasets() -> None:
    event = openlineage_run_event(
        "START", run_id="run-1", job_name="etl", inputs=[_raw()], job_type="PIPELINE"
    )

    assert event["eventType"] == "START"
    assert event["producer"] == PRODUCER
    assert PRODUCER.startswith("https://pypi.org/project/di-effect-governance/")
    assert event["run"] == {"runId": "run-1"}
    assert event["job"]["facets"] == {
        "jobType": {"processingType": "BATCH", "integration": "DI_EFFECT", "jobType": "PIPELINE"}
    }
    assert event["inputs"] == [_raw()]
    assert event["outputs"] == []


def test_the_run_event_carries_its_parent_run() -> None:
    event = openlineage_run_event(
        "COMPLETE",
        run_id="run-2",
        job_name="etl.step",
        parent_run_id="run-1",
        parent_job_namespace="di-effect",
        parent_job_name="etl",
    )

    assert event["run"]["facets"]["parent"] == {
        "run": {"runId": "run-1"},
        "job": {"namespace": "di-effect", "name": "etl"},
    }


def test_a_parent_run_needs_its_job() -> None:
    with pytest.raises(ValueError, match="parent_job_name"):
        openlineage_run_event(
            "START",
            run_id="run-2",
            job_name="etl.step",
            parent_run_id="run-1",
            parent_job_namespace="di-effect",
        )


def test_the_run_event_refuses_a_dataset_without_a_namespace() -> None:
    with pytest.raises(ValueError, match="'raw' has no namespace"):
        openlineage_run_event("START", run_id="run-1", job_name="etl", inputs=[{"name": "raw"}])


def test_openlineage_run_event_facets() -> None:
    event = openlineage_run_event(
        "START",
        run_id="run-1",
        job_name="etl",
        run_facets={"ir": {"pipeline.ir.hash": "sha256:abc"}},
        job_facets={"meta": {"team": "data"}},
    )
    assert event["run"]["facets"]["ir"]["pipeline.ir.hash"] == "sha256:abc"
    assert event["job"]["facets"]["meta"]["team"] == "data"


def test_openlineage_run_event_ir_envelope() -> None:
    event = openlineage_run_event(
        "START",
        run_id="run-1",
        job_name="etl",
        ir_envelope={"pipeline.ir.hash": "sha256:abc"},
    )
    assert event["run"]["facets"]["ir"]["pipeline.ir.hash"] == "sha256:abc"


def test_emit_openlineage_event_rebuilds_the_payload_as_the_sdk_run_event() -> None:
    client = FakeClient()
    payload = openlineage_run_event(
        "COMPLETE",
        run_id="run-2",
        job_name="etl",
        inputs=[_raw()],
        outputs=[
            openlineage_dataset(
                NAMESPACE,
                "public.curated",
                fields=[{"name": "id", "type": "bigint"}],
                column_lineage={"id": [(NAMESPACE, "public.raw", "id")]},
            )
        ],
        parent_run_id="run-1",
        parent_job_namespace="di-effect",
        parent_job_name="pipeline",
        event_time="2026-01-02T03:04:05+00:00",
        run_facets={"ir": {"pipeline.ir.hash": "sha256:abc"}},
    )

    result = emit_openlineage_event(
        payload, client=client, openlineage_module=FakeOpenLineageModule
    )

    assert result == payload
    (emitted,) = client.events
    assert isinstance(emitted, FakeRunEvent)
    assert emitted.fields["eventTime"] == "2026-01-02T03:04:05+00:00"
    assert emitted.fields["producer"] == PRODUCER
    assert emitted.fields["eventType"] is FakeRunState.COMPLETE
    run = emitted.fields["run"].fields
    assert run["runId"] == "run-2"
    assert run["facets"]["ir"] == {"pipeline.ir.hash": "sha256:abc"}
    parent = run["facets"]["parent"]
    assert type(parent).__name__ == "ParentRunFacet"
    assert parent.fields["run"].fields == {"runId": "run-1"}
    assert parent.fields["job"].fields == {"namespace": "di-effect", "name": "pipeline"}
    job = emitted.fields["job"].fields
    assert (job["namespace"], job["name"]) == ("di-effect", "etl")
    assert job["facets"]["jobType"].fields == {
        "processingType": "BATCH",
        "integration": "DI_EFFECT",
        "jobType": "STEP",
    }
    (source,) = emitted.fields["inputs"]
    (target,) = emitted.fields["outputs"]
    assert isinstance(source, FakeInputDataset)
    assert isinstance(target, FakeOutputDataset)
    assert source.fields == {"namespace": NAMESPACE, "name": "public.raw", "facets": {}}
    schema = target.fields["facets"]["schema"]
    assert [field.fields for field in schema.fields["fields"]] == [{"name": "id", "type": "bigint"}]
    lineage = target.fields["facets"]["columnLineage"].fields["fields"]
    (source_field,) = lineage["id"].fields["inputFields"]
    assert source_field.fields == {"namespace": NAMESPACE, "name": "public.raw", "field": "id"}


def test_emit_openlineage_event_builds_the_client_from_the_module() -> None:
    payload = openlineage_run_event("START", run_id="run-1", job_name="etl")

    result = emit_openlineage_event(payload, openlineage_module=FakeOpenLineageModule)

    assert result == payload
    (emitted,) = FakeOpenLineageClient.last_instance.events
    assert isinstance(emitted, FakeRunEvent)
    assert emitted.fields["eventType"] is FakeRunState.START


def test_emit_openlineage_event_imports_the_real_sdk_submodules(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    payload = openlineage_run_event("START", run_id="run-1", job_name="etl")

    class ClientModule:
        OpenLineageClient = FakeOpenLineageClient

    def fake_import_sdk(module_name: str, *, label: str) -> object:
        assert label == "openlineage"
        if module_name == "openlineage.client":
            return ClientModule
        if module_name == "openlineage.client.event_v2":
            return FakeEvents
        if module_name == "openlineage.client.facet_v2.job_type_job":
            return FAKE_FACETS.job_type_job
        raise ImportError(module_name)

    monkeypatch.setattr(openlineage_module, "import_sdk", fake_import_sdk)

    result = emit_openlineage_event(
        payload,
        openlineage_module=TestNamespace(__name__="openlineage"),
    )

    assert result == payload
    (emitted,) = FakeOpenLineageClient.last_instance.events
    assert isinstance(emitted, FakeRunEvent)


def test_emit_openlineage_event_rejects_an_event_type_the_sdk_does_not_know() -> None:
    payload = openlineage_run_event("BOGUS", run_id="run-1", job_name="etl")

    with pytest.raises(ValueError, match="BOGUS"):
        emit_openlineage_event(
            payload, client=FakeClient(), openlineage_module=FakeOpenLineageModule
        )


def test_emit_openlineage_event_rejects_a_payload_whose_run_is_no_mapping() -> None:
    payload = dict(openlineage_run_event("START", run_id="run-1", job_name="etl"))
    payload["run"] = "run-1"

    with pytest.raises(TypeError, match="'run'"):
        emit_openlineage_event(
            payload, client=FakeClient(), openlineage_module=FakeOpenLineageModule
        )


def test_emit_openlineage_event_needs_the_sdk_also_with_a_client(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeOptional:
        def require(self, _feature: object = "") -> NoReturn:
            raise DependencyError("missing")

    patch_dependency(monkeypatch, INTEGRATION_OPENLINEAGE, FakeOptional())
    client = FakeClient()

    with pytest.raises(DependencyError):
        emit_openlineage_event({"eventType": "START"}, client=client)
    assert client.events == []


def test_emit_openlineage_event_requires_emit() -> None:
    payload = openlineage_run_event("START", run_id="run-1", job_name="etl")

    class NoEmit:
        pass

    with pytest.raises(AttributeError):
        emit_openlineage_event(payload, client=NoEmit(), openlineage_module=FakeOpenLineageModule)


def test_emit_openlineage_event_client_not_found() -> None:
    payload = openlineage_run_event("START", run_id="run-1", job_name="etl")

    class EmptyModule:
        pass

    with pytest.raises(AttributeError):
        emit_openlineage_event(payload, openlineage_module=EmptyModule)


def test_openlineage_dependency_error_passthrough(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = {"eventType": "START"}

    class FakeOptional:
        def __init__(self, exc: object) -> None:
            self._exc = exc

        def require(self, _feature: object = "") -> NoReturn:
            raise self._exc

    err = DependencyError("missing")
    patch_dependency(monkeypatch, INTEGRATION_OPENLINEAGE, FakeOptional(err))
    with pytest.raises(DependencyError):
        emit_openlineage_event(payload)


def test_openlineage_dependency_error_wrapped(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = {"eventType": "START"}

    class FakeOptional:
        def __init__(self, exc: object) -> None:
            self._exc = exc

        def require(self, _feature: object = "") -> NoReturn:
            raise self._exc

    patch_dependency(monkeypatch, INTEGRATION_OPENLINEAGE, FakeOptional(RuntimeError("boom")))
    with pytest.raises(DependencyError) as excinfo:
        emit_openlineage_event(payload)
    assert "Failed to import openlineage" in excinfo.value.message


def test_the_event_time_uses_the_z_designator() -> None:
    event = openlineage_run_event("START", run_id="run-1", job_name="etl")

    assert str(event["eventTime"]).endswith("Z")
    assert "+00:00" not in str(event["eventTime"])


def test_a_field_without_a_type_is_sent_without_one() -> None:
    payload = openlineage_dataset(NAMESPACE, "public.raw", fields=[{"name": "id"}])

    assert payload["facets"] == {"schema": {"fields": [{"name": "id"}]}}


def test_a_field_without_a_name_is_refused_with_its_dataset() -> None:
    with pytest.raises(ValueError, match="'public.raw' has a field without a name"):
        openlineage_dataset(NAMESPACE, "public.raw", fields=[{"type": "bigint"}])


@pytest.mark.parametrize(
    ("argument", "value"),
    [("job_type", "QUERY"), ("processing_type", "batch")],
)
def test_a_job_or_processing_type_outside_its_set_is_refused(argument: str, value: str) -> None:
    with pytest.raises(ValueError, match=f"{argument} must be one of"):
        openlineage_run_event("START", run_id="run-1", job_name="etl", **{argument: value})

"""Tests for applying the projected Kubernetes Namespace manifests through kubectl."""

# ============================================================================
# Imports
# ============================================================================

import json

import pytest

from di_effect_governance.policy.declaration import PolicyList
from di_effect_governance.policy.declaration import PolicyRule
from di_effect_governance.policy.kubernetes_provisioning import KubernetesProvisioning
from di_effect_governance.policy.kubernetes_provisioning import apply_kubernetes_namespaces
from di_effect_governance.policy.native_owners import kubernetes_namespaces

# ============================================================================
# Private Helpers
# ============================================================================


def _policy() -> PolicyList:
    return PolicyList(
        version="2026-12-31.1",
        rules=(
            PolicyRule(
                rule_id="quant-reads",
                subject="agent:research",
                team="Quant Team",
                actions=("read",),
                resource="curated.bars",
            ),
            PolicyRule(
                rule_id="platform-reads",
                subject="agent:ops",
                team="platform",
                actions=("read",),
                resource="curated.bars",
            ),
        ),
    )


class _Cluster:
    """A kubectl stand-in: created first, unchanged when the manifest is equal, else configured."""

    def __init__(self) -> None:
        self.seen: list[dict[str, object]] = []
        self.state: dict[str, str] = {}

    def apply(self, manifest: str) -> str:
        parsed = json.loads(manifest)
        self.seen.append(parsed)
        name = parsed["metadata"]["name"]
        text = manifest
        if name not in self.state:
            self.state[name] = text
            return f"namespace/{name} created"
        if self.state[name] == text:
            return f"namespace/{name} unchanged"
        self.state[name] = text
        return f"namespace/{name} configured"


# ============================================================================
# Tests
# ============================================================================


def test_namespaces_are_created_and_a_rerun_reports_them_unchanged() -> None:
    manifests = kubernetes_namespaces(_policy())
    cluster = _Cluster()

    first = apply_kubernetes_namespaces(cluster, manifests)

    assert first == KubernetesProvisioning(
        created=("di-team-quant-team", "di-team-platform"),
        configured=(),
        unchanged=(),
    )
    assert cluster.seen == [dict(manifest) for manifest in manifests]

    cluster.seen.clear()
    second = apply_kubernetes_namespaces(cluster, manifests)

    assert second == KubernetesProvisioning(
        created=(),
        configured=(),
        unchanged=("di-team-quant-team", "di-team-platform"),
    )
    assert cluster.seen == [dict(manifest) for manifest in manifests]

    changed = (
        {
            "apiVersion": "v1",
            "kind": "Namespace",
            "metadata": {
                "name": "di-team-quant-team",
                "annotations": {"di-effect/team": "Quant Team Renamed"},
            },
        },
    )
    third = apply_kubernetes_namespaces(cluster, changed)

    assert third == KubernetesProvisioning(
        created=(),
        configured=("di-team-quant-team",),
        unchanged=(),
    )


def test_an_unsafe_manifest_is_refused_before_any_apply() -> None:
    safe = kubernetes_namespaces(_policy())[0]
    unsafe = (
        {
            "apiVersion": "v1",
            "kind": "Namespace",
            "metadata": {"name": "Bad Name", "annotations": {"di-effect/team": "x"}},
        },
        {
            "apiVersion": "v1",
            "kind": "ConfigMap",
            "metadata": {"name": "di-team-conf", "annotations": {}},
        },
        {
            "apiVersion": "v1",
            "kind": "Namespace",
            "metadata": {"name": "di-team-bad-annotation", "annotations": {"a": 1}},
        },
        {
            "apiVersion": "v1",
            "kind": "Namespace",
            "metadata": {"name": "di-team-" + "a" * 40, "annotations": {}},
        },
        {"apiVersion": "v1", "kind": "Namespace"},
        {
            "apiVersion": "v1",
            "kind": "Namespace",
            "metadata": {"name": "di-team-no-annotations"},
        },
        {
            "apiVersion": "v1beta1",
            "kind": "Namespace",
            "metadata": {"name": "di-team-old", "annotations": {}},
        },
        {
            "apiVersion": "v1",
            "kind": "Namespace",
            "metadata": {"name": 7, "annotations": {}},
        },
        {
            "apiVersion": "v1",
            "kind": "Namespace",
            "metadata": {"name": "di-team-" + "a" * 23, "annotations": {}},
        },
    )
    for manifest in unsafe:
        cluster = _Cluster()
        with pytest.raises(ValueError):
            apply_kubernetes_namespaces(cluster, (manifest,))
        assert cluster.seen == []
        with pytest.raises(ValueError):
            apply_kubernetes_namespaces(cluster, (safe, manifest))
        assert cluster.seen == []


def test_an_unexpected_kubectl_answer_is_refused() -> None:
    class _Runner:
        def apply(self, manifest: str) -> str:
            name = json.loads(manifest)["metadata"]["name"]
            return f'namespaces "{name}" deleted'

    with pytest.raises(RuntimeError, match="di-team-quant-team"):
        apply_kubernetes_namespaces(_Runner(), kubernetes_namespaces(_policy())[:1])


def test_the_name_length_boundary_is_the_prefix_plus_the_slug_limit() -> None:
    class _Runner:
        def apply(self, manifest: str) -> str:
            name = json.loads(manifest)["metadata"]["name"]
            return f"namespace/{name} created"

    longest = "di-team-" + "a" * 22
    manifest = {
        "apiVersion": "v1",
        "kind": "Namespace",
        "metadata": {"name": longest, "annotations": {}},
    }
    result = apply_kubernetes_namespaces(_Runner(), (manifest,))

    assert result.created == (longest,)


def test_extra_manifest_fields_do_not_reach_kubectl() -> None:
    class _Runner:
        def __init__(self) -> None:
            self.seen: list[dict[str, object]] = []

        def apply(self, manifest: str) -> str:
            self.seen.append(json.loads(manifest))
            name = json.loads(manifest)["metadata"]["name"]
            return f"namespace/{name} created"

    runner = _Runner()
    manifest = {
        "apiVersion": "v1",
        "kind": "Namespace",
        "metadata": {
            "name": "di-team-quant",
            "annotations": {"di-effect/team": "Quant"},
            "labels": {"extra": "x"},
        },
        "spec": {"finalizers": ["kubernetes"]},
    }

    apply_kubernetes_namespaces(runner, (manifest,))

    assert runner.seen == [
        {
            "apiVersion": "v1",
            "kind": "Namespace",
            "metadata": {"name": "di-team-quant", "annotations": {"di-effect/team": "Quant"}},
        }
    ]


def test_an_answer_for_another_namespace_is_refused() -> None:
    class _Runner:
        def apply(self, manifest: str) -> str:
            return "namespace/di-team-other created"

    with pytest.raises(RuntimeError, match="di-team-quant-team"):
        apply_kubernetes_namespaces(_Runner(), kubernetes_namespaces(_policy())[:1])


def test_a_runner_error_midway_keeps_the_namespaces_already_applied() -> None:
    class _Runner:
        def __init__(self) -> None:
            self.seen: list[str] = []

        def apply(self, manifest: str) -> str:
            name = json.loads(manifest)["metadata"]["name"]
            self.seen.append(name)
            if name == "di-team-platform":
                raise RuntimeError("connection refused")
            return f"namespace/{name} created"

    runner = _Runner()

    with pytest.raises(RuntimeError, match="connection refused"):
        apply_kubernetes_namespaces(runner, kubernetes_namespaces(_policy()))

    assert runner.seen == ["di-team-quant-team", "di-team-platform"]

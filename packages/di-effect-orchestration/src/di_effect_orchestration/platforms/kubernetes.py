"""Kubernetes execution shell: one partition Pod per compiled task resource.

Responsibility: project the kit's ``Resource`` declaration into a Kubernetes Pod manifest.
Usage: import from the Kubernetes deployment guide, orchestrator projections and focused tests.
Boundary: pure manifest projection only; no cluster client, no scheduling or lifecycle operations.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_orchestration.runtime.ir import Resource

# ============================================================================
# Types and Constants
# ============================================================================

QUEUE_LABEL = "di-effect/queue"
_SERVICE_ACCOUNT_MESSAGE = "a partition Pod requires a service account"
_ENGINE_MEMORY_MESSAGE = (
    "engine memory limit {engine} MB must not be higher than the Pod memory limit {pod} MB"
)

# ============================================================================
# Public API
# ============================================================================


def cpu_quantity(cpu: float) -> str:
    """Return a Kubernetes CPU quantity string."""
    if float(cpu).is_integer():
        return str(int(cpu))
    return f"{round(cpu * 1000)}m"


def memory_quantity(memory_mb: int) -> str:
    """Return a Kubernetes memory quantity string."""
    return f"{int(memory_mb)}Mi"


def build_pod_manifest(
    resource: Resource,
    *,
    name: str,
    image: str,
    engine_memory_mb: int | None = None,
    command: tuple[str, ...] = (),
    env: Mapping[str, str] | None = None,
) -> Mapping[str, object]:
    """Return one partition Pod manifest whose requests and limits come from the resource.

    ``resource.memory_mb`` is both the Pod memory limit and the engine's memory limit; an engine
    limit higher than the Pod's is refused. A Pod is refused when the resource declares no service
    account, because a partition runs under a prebuilt workload identity.
    """
    pod_name = normalize_non_empty_str(name, field="name")
    pod_image = normalize_non_empty_str(image, field="image")
    if resource.service_account is None:
        raise ValueError(_SERVICE_ACCOUNT_MESSAGE)
    if engine_memory_mb is not None and engine_memory_mb > resource.memory_mb:
        raise ValueError(
            _ENGINE_MEMORY_MESSAGE.format(engine=engine_memory_mb, pod=resource.memory_mb)
        )
    quantities = {
        "cpu": cpu_quantity(resource.cpu),
        "memory": memory_quantity(resource.memory_mb),
    }
    container: dict[str, object] = {
        "name": "engine",
        "image": pod_image,
        "resources": {"requests": dict(quantities), "limits": dict(quantities)},
    }
    if command:
        container["command"] = [normalize_non_empty_str(item, field="command") for item in command]
    if env:
        container["env"] = [
            {"name": normalize_non_empty_str(key, field="env"), "value": str(value)}
            for key, value in dict(env).items()
        ]
    spec: dict[str, object] = {
        "restartPolicy": "Never",
        "serviceAccountName": resource.service_account,
        "containers": [container],
    }
    if resource.priority is not None:
        spec["priorityClassName"] = resource.priority
    return {
        "apiVersion": "v1",
        "kind": "Pod",
        "metadata": {"name": pod_name, "labels": {QUEUE_LABEL: resource.queue}},
        "spec": spec,
    }

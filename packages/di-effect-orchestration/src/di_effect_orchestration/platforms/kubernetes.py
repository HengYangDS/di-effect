"""Kubernetes execution shell: one partition Pod per compiled task resource.

Responsibility: project the kit's ``Resource`` declaration into a Kubernetes Pod manifest.
Usage: import from the Kubernetes deployment guide, orchestrator projections and focused tests.
Boundary: pure manifest projection only; no cluster client, no scheduling or lifecycle operations.
"""

# ============================================================================
# Imports
# ============================================================================

import math
import re
from collections.abc import Mapping

from di_effect_orchestration.runtime.ir import Resource

# ============================================================================
# Types and Constants
# ============================================================================

QUEUE_LABEL = "di-effect/queue"
KUEUE_QUEUE_LABEL = "kueue.x-k8s.io/queue-name"
ENGINE_MEMORY_ENV = "DI_EFFECT_ENGINE_MEMORY_MB"
_SERVICE_ACCOUNT_MESSAGE = "a partition Pod requires a service account"
_ENGINE_MEMORY_MESSAGE = (
    "engine memory limit {engine} MB must not be higher than the Pod memory limit {pod} MB"
)
_DNS_SUBDOMAIN = re.compile(r"^[a-z0-9]([-a-z0-9]*[a-z0-9])?(\.[a-z0-9]([-a-z0-9]*[a-z0-9])?)*$")
_DNS_MAX_LENGTH = 253

# ============================================================================
# Public API
# ============================================================================


def cpu_quantity(cpu: float) -> str:
    """Return a Kubernetes CPU quantity string; a positive fraction rounds up to millicores."""
    if float(cpu).is_integer():
        return str(int(cpu))
    return f"{math.ceil(cpu * 1000)}m"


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
    limit higher than the Pod's is refused and passed as ``DI_EFFECT_ENGINE_MEMORY_MB``.
    A Pod is refused when the resource declares no service account, because a partition runs
    under a prebuilt workload identity. The queue is the Kueue LocalQueue label.
    """
    pod_name = _dns_name(name, "name")
    pod_image = _text(image, "image")
    if resource.service_account is None:
        raise ValueError(_SERVICE_ACCOUNT_MESSAGE)
    engine_limit = (
        resource.memory_mb
        if engine_memory_mb is None
        else _positive_int(engine_memory_mb, "engine_memory_mb")
    )
    if engine_limit > resource.memory_mb:
        raise ValueError(_ENGINE_MEMORY_MESSAGE.format(engine=engine_limit, pod=resource.memory_mb))
    quantities = {
        "cpu": cpu_quantity(resource.cpu),
        "memory": memory_quantity(resource.memory_mb),
    }
    entries: list[dict[str, str]] = [{"name": ENGINE_MEMORY_ENV, "value": str(engine_limit)}]
    for key, value in dict(env or {}).items():
        if key == ENGINE_MEMORY_ENV:
            raise ValueError(f"env must not set {ENGINE_MEMORY_ENV}")
        entries.append({"name": _text(key, "env"), "value": str(value)})
    container: dict[str, object] = {
        "name": "engine",
        "image": pod_image,
        "resources": {"requests": dict(quantities), "limits": dict(quantities)},
        "env": entries,
    }
    if command:
        container["command"] = [_text(item, "command") for item in command]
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
        "metadata": {
            "name": pod_name,
            "labels": {QUEUE_LABEL: resource.queue, KUEUE_QUEUE_LABEL: resource.queue},
        },
        "spec": spec,
    }


def _text(value: object, name: str) -> str:
    """Return non-empty stripped text or refuse the value."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value.strip()


def _dns_name(value: object, name: str) -> str:
    """Return a Kubernetes DNS-1123 subdomain name or refuse the value."""
    text = _text(value, name)
    if len(text) > _DNS_MAX_LENGTH or not _DNS_SUBDOMAIN.match(text):
        raise ValueError(f"{name} must be a Kubernetes DNS-1123 subdomain name")
    return text


def _positive_int(value: object, name: str) -> int:
    """Return a positive integer or refuse the value."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an integer")
    if value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value

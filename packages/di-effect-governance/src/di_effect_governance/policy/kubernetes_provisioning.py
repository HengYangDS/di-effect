"""Apply the projected Kubernetes Namespace manifests through kubectl.

Responsibility: apply each projected Namespace manifest once through a kubectl runner and report
the created, configured and unchanged namespaces.
Usage: pass a runner that runs `kubectl apply -f -` with the manifest on stdin and the output of
kubernetes_namespaces(policy).
Boundary: no Kubernetes client, kubeconfig or RBAC; no deletion of namespaces.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import re
from collections.abc import Mapping
from collections.abc import Sequence
from typing import Protocol

from attrs import frozen

from di_effect_governance.policy.native_owners import NATIVE_NAME_PREFIX
from di_effect_governance.policy.native_owners import SLUG_MAX_LENGTH

# ============================================================================
# Types and Constants
# ============================================================================

__all__ = (
    "KubectlRunner",
    "KubernetesProvisioning",
    "apply_kubernetes_namespaces",
)

_MAX_NAME = len(NATIVE_NAME_PREFIX) + SLUG_MAX_LENGTH
_SAFE_NAME = re.compile(rf"{re.escape(NATIVE_NAME_PREFIX)}[a-z0-9]+(?:-[a-z0-9]+)*")
_ACTIONS = ("created", "configured", "unchanged")


# ============================================================================
# Public API
# ============================================================================


class KubectlRunner(Protocol):
    """Apply one Namespace manifest through kubectl and return its output."""

    def apply(self, manifest: str) -> str:
        """Apply the JSON manifest and return kubectl's output."""


@frozen
class KubernetesProvisioning:
    """What one application of the Namespace manifests created, configured and left unchanged."""

    created: tuple[str, ...]
    configured: tuple[str, ...]
    unchanged: tuple[str, ...]


def apply_kubernetes_namespaces(
    kubectl: KubectlRunner, namespaces: Sequence[Mapping[str, object]]
) -> KubernetesProvisioning:
    """Apply each manifest once; kubectl's word decides created, configured or unchanged."""
    manifests = tuple(_validated(manifest) for manifest in namespaces)
    buckets: dict[str, list[str]] = {action: [] for action in _ACTIONS}
    for name, manifest in manifests:
        action = _action(name, kubectl.apply(manifest))
        buckets[action].append(name)
    return KubernetesProvisioning(
        created=tuple(buckets["created"]),
        configured=tuple(buckets["configured"]),
        unchanged=tuple(buckets["unchanged"]),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _validated(manifest: Mapping[str, object]) -> tuple[str, str]:
    """Return the manifest's name and its JSON, or refuse one outside the projected form."""
    if manifest.get("apiVersion") != "v1" or manifest.get("kind") != "Namespace":
        raise ValueError(f"not a v1 Namespace manifest: {manifest.get('kind')!r}")
    metadata = manifest.get("metadata")
    name = metadata.get("name") if isinstance(metadata, Mapping) else None
    annotations = metadata.get("annotations") if isinstance(metadata, Mapping) else None
    if not isinstance(name, str) or len(name) > _MAX_NAME or not _SAFE_NAME.fullmatch(name):
        raise ValueError(f"unsafe Namespace name {name!r}")
    if not isinstance(annotations, Mapping) or not all(
        isinstance(key, str) and isinstance(value, str) for key, value in annotations.items()
    ):
        raise ValueError(f"Namespace {name!r} has no string annotations mapping")
    return name, json.dumps(manifest)


def _action(name: str, output: str) -> str:
    """Return kubectl's word for the namespace, or raise when the output is not its line."""
    line = output.strip().splitlines()[-1] if output.strip() else ""
    resource, _, action = line.partition(" ")
    if resource == f"namespace/{name}" and action in _ACTIONS:
        return action
    raise RuntimeError(f"kubectl answered {output.strip()!r} for namespace {name!r}")

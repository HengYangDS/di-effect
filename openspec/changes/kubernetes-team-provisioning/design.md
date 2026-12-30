# Design: Kubernetes Team Provisioning

## Context

`di_effect_governance.policy.native_owners.kubernetes_namespaces(policy)` returns one Namespace
manifest per team: `apiVersion` `v1`, `kind` `Namespace`, `metadata.name` the native name
`di-team-<slug>` and the annotation `di-effect/team` carrying the team string (DR-0095). It
calls no native API. Measured on 2026-12-31 against OrbStack's Kubernetes cluster with
`kubectl apply -f -` (`build/evidence/kubernetes-team-provisioning/probe_ns_results.json`):
the first apply prints `namespace/di-team-quant-team created`; a repeated apply prints
`namespace/di-team-quant-team unchanged`; an apply with a changed annotation prints
`namespace/di-team-quant-team configured`; a name with a space is refused with "a lowercase
RFC 1123 label must consist of lower case alphanumeric characters or '-'"; a manifest without
annotations is accepted; a namespace deletes with `kubectl delete namespace`.

## Goals / Non-Goals

- Goals: apply the projected Namespace manifests through kubectl idempotently; validate the
  manifest before any call; tests; a decision record; the spec delta and guide text.
- Non-Goals: deleting namespaces no longer declared; Kubernetes RBAC, service accounts and role
  bindings; a Kubernetes client dependency or kubeconfig handling.

## Decisions

- **A kubectl runner protocol, not a dependency.** `KubectlRunner` is a one-method protocol,
  `apply(manifest: str) -> str`: the caller runs `kubectl apply -f -` with the manifest JSON on
  stdin and returns its output. The governance package imports no Kubernetes client and ships
  no connection code.
- **Apply every manifest once and read kubectl's own word.** `kubectl apply` is idempotent: it
  creates a missing namespace, leaves an identical one unchanged and configures a changed
  annotation. The last word of the output line (`created`, `configured`, `unchanged`) is the
  result; the line must start with `namespace/<name>` for the manifest's name, and anything
  else raises `RuntimeError`.
- **Safe manifests only, checked before any apply.** Each manifest MUST be a `v1` `Namespace`
  whose `metadata.name` matches `^di-team-[a-z0-9]+(?:-[a-z0-9]+)*$` and holds at most the
  native prefix plus `SLUG_MAX_LENGTH` characters, and whose `metadata.annotations` is a
  mapping of strings. Anything else is refused with `ValueError` before the first call.
- **What the call returns.** A frozen `KubernetesProvisioning`: the created, configured and
  unchanged namespace names, in input order.
- **Errors raise.** A runner error propagates as it is; the namespaces already applied stay
  applied and a re-run converges.

## Survey

`tool-survey "kubernetes namespace apply provisioning"` ran on 2026-12-31 before this change:
no installed Skill, library entry or CLI applies the kit's projected manifests; kubectl is the
native CLI the caller wraps in the runner.

## Risks / Trade-offs

- Namespaces no longer declared are not deleted; reconciliation is a later change.
- The runner is trusted to point kubectl at the cluster and to hold credentials; the kit adds
  no kubeconfig or permission check.
- The name check refuses a manifest built by hand outside the projected native form.

## Migration Plan

None: new module and tests only.

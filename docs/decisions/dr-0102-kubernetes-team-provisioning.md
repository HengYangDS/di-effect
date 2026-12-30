---
subject: di-effect:decision:kubernetes-team-provisioning
role: decision
state: canonical
decision_id: DR-0102
decision_status: accepted
date: 2026-12-31
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0095
---

# DR-0102: The Projected Kubernetes Namespace Manifests Are Applied Through kubectl

## Context

DR-0095 projects a policy list's teams to native owner declarations, including one Kubernetes
Namespace manifest per team, and calls no native API. DR-0100 applied the DolphinDB
declarations through a script runner and DR-0101 the OpenMetadata teams through the REST API.
On 2026-12-31 the owner continued the same work for Kubernetes. The Namespace API was measured
on 2026-12-31 against OrbStack's Kubernetes cluster, kubectl's `apply` reading the
manifest from standard input
(`build/evidence/kubernetes-team-provisioning/probe_ns_results.json`): the first apply prints
"namespace/di-team-quant-team created"; a repeated apply prints "namespace/di-team-quant-team
unchanged"; an apply whose annotation changed prints "namespace/di-team-quant-team configured";
a name with a space is refused with "a lowercase RFC 1123 label must consist of lower case
alphanumeric characters or '-'"; a manifest without annotations is accepted.

## Decision

**The kit ships `di_effect_governance.policy.kubernetes_provisioning.apply_kubernetes_namespaces`,
which applies the projected Namespace manifests through a kubectl runner.**

- **A one-method runner, no client dependency.** `KubectlRunner` is a protocol with
  `apply(manifest: str) -> str`: the caller runs kubectl's `apply` with the manifest JSON on stdin
  and returns its output. The governance package imports no Kubernetes client and
  ships no kubeconfig handling.
- **Apply every manifest once and read kubectl's word.** kubectl's apply is idempotent: it
  creates a missing namespace, leaves an identical one unchanged and configures a changed
  annotation. The output's last line must read "namespace/<name> <action>" with the manifest's
  name and the action "created", "configured" or "unchanged"; anything else raises
  `RuntimeError`. The three actions are reported in `created`, `configured` and `unchanged`,
  in input order.
- **Safe manifests only, checked before any apply.** Each manifest MUST be a `v1` `Namespace`
  whose `metadata.name` matches `^di-team-[a-z0-9]+(?:-[a-z0-9]+)*$` and holds at most the
  native prefix plus `SLUG_MAX_LENGTH` characters, and whose `metadata.annotations` is a
  mapping of strings. Anything else is refused with `ValueError` before the first call.
- **Errors raise.** A runner error propagates as it is; the namespaces already applied stay
  applied and a re-run converges.

## Alternatives Rejected

- **A Kubernetes client library.** It would add a dependency, kubeconfig and credential
  handling to the governance package; kubectl is the native CLI and the caller wraps it.
- **Reading the namespace first and creating only missing ones.** kubectl's apply already
  answers created, configured or unchanged in one call (measured), so a read adds a call and a
  race without a benefit.
- **Deleting namespaces no longer declared.** Reconciliation of removed declarations needs a
  policy of removal and an audit trail; it stays out of this change.

## Consequences and Boundary

DR-0095 is updated in part: `relations.updated_by` lists DR-0102, and its closing passages
carry the Kubernetes application with "(Added to by DR-0102.)". The Change
`kubernetes-team-provisioning` adds the module, its tests, the data-platform requirement and
the guide text. Out of scope and unproved: deleting namespaces; Kubernetes RBAC, service
accounts and role bindings; a Kubernetes client dependency.

## Evidence and Revisit

Read on 2026-12-31 from the unit tests in
`tests/unit/di_effect_governance/test_kubernetes_provisioning.py`: two projected manifests are
created on the first run, unchanged on the second, a changed annotation is reported as
configured, an unsafe manifest raises `ValueError` with the runner called no time, and an
unexpected kubectl answer raises `RuntimeError`. A live probe on 2026-12-31 ran
`apply_kubernetes_namespaces` through kubectl against the OrbStack cluster
(`build/evidence/kubernetes-team-provisioning/probe_apply.py` and
`probe_apply_results.json`): the first run created `di-team-quant-team` and
`di-team-platform`, the second reported both unchanged, and a third run with a changed
annotation reported `di-team-quant-team` configured. The namespaces were deleted and the
cluster stopped after the run.

Revisit when a deployment deletes namespaces no longer declared; when Kubernetes RBAC or
service accounts enter; or when a manifest field beyond name and annotations is needed.

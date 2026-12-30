# Tasks

## 1. Decision record

- [x] 1.1 Write DR-0102 in the record form. Done when it records the provisioning call, the
      measured Kubernetes behaviour, the safe-manifest rule and the out-of-scope items, and
      DR-0095 carries its updated passage.

## 2. Kit change

- [x] 2.1 Add `di_effect_governance.policy.kubernetes_provisioning` with
      `KubernetesProvisioning`, `KubectlRunner` and `apply_kubernetes_namespaces`. Done when
      each manifest is applied once, an output word `created`, `configured` or `unchanged` is
      reported, an unexpected output raises `RuntimeError`, and an unsafe manifest is refused
      before any call.

## 3. Tests

- [x] 3.1 Add the acceptance tests named in the spec delta. Done when they pass.

## 4. Live probe

- [x] 4.1 Run `apply_kubernetes_namespaces` through kubectl against the OrbStack cluster: a
      policy list with two teams applied twice, one annotation changed between runs. Done when
      the results are saved under `build/evidence/kubernetes-team-provisioning/`, the
      namespaces are deleted and the cluster is stopped.

## 5. Documentation

- [x] 5.1 Update the governance guide. Done when it states the provisioning call, its
      idempotence and the safe-manifest rule.

## 6. Checks

- [x] 6.1 Run OpenSpec validation, Ruff, Prettier, the type check and the governance tests.
      Done when all pass.

## 7. Review fixes

- [x] 7.1 Fix the independent review findings: send only the canonical manifest fields to
      kubectl, share the native name check as `native_owners.is_native_name`, add the missing
      refusal boundary and runner-error tests, name the parameter `manifests`, state the
      `RuntimeError` scenario in the spec delta and update DR-0095's revisit trigger.

# data-platform Delta

## ADDED Requirements

### Requirement: The projected Kubernetes Namespace manifests are applied through kubectl

The kit MUST apply the projected Kubernetes Namespace manifests through a kubectl runner: apply
each manifest once and report the created, configured and unchanged namespaces. It MUST refuse a
manifest outside its safe set before applying any, and raise `RuntimeError` when kubectl's
answer is not a `namespace/<name>` line with one of the three words.

#### Scenario: Namespaces are created and a re-run reports them unchanged

- GIVEN two projected Namespace manifests from a policy list and a runner whose first apply of
  each name answers `created` and second answers `unchanged`
- WHEN the manifests are applied twice
- THEN the first run MUST report both as created, the second MUST report both as unchanged, and
  each run MUST apply each manifest once
- Acceptance:
  tests/unit/di_effect_governance/test_kubernetes_provisioning.py::test_namespaces_are_created_and_a_rerun_reports_them_unchanged

#### Scenario: An unsafe manifest is refused before any apply

- GIVEN a manifest with a space in the name, a manifest whose kind is not Namespace and a
  manifest with a non-string annotation
- WHEN the manifests are applied
- THEN each MUST raise `ValueError` with the runner called no time
- Acceptance:
  tests/unit/di_effect_governance/test_kubernetes_provisioning.py::test_an_unsafe_manifest_is_refused_before_any_apply

#### Scenario: An unexpected kubectl answer raises RuntimeError

- GIVEN a manifest and a runner whose output names another namespace or another word
- WHEN the manifest is applied
- THEN the call MUST raise `RuntimeError`
- Acceptance:
  tests/unit/di_effect_governance/test_kubernetes_provisioning.py::test_an_unexpected_kubectl_answer_is_refused

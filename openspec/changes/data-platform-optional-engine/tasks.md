# Tasks

## 1. The sentence

- [x] 1.1 Add the sentence to `docs/guides/data-platform/ecosystem-integration-mechanisms.md` stating that Great Expectations and dbt are optional integrations and the built-in checks run without either. Completion: the sentence is in the guide.
- [x] 1.2 Run `tests/unit/repository/test_data_platform_claims.py`. Completion: all three tests pass.

## 2. Verification

- [x] 2.1 `mise run fix` exits 0; `openspec validate data-platform-optional-engine --strict` passes.
- [ ] 2.2 The full proof on the combined head (both archive commits) passes.

# Design: ci-quality-json-boundary-test-helper-20260608

## Decision

Use `tests._json.load_json_document_file` at the notebook file boundary instead of adding a local
wrapper or keeping direct `json.loads(path.read_text(...))`.

## Rationale

The text-boundary proof already points tests at the shared `tests._json` helpers. Reusing that
helper keeps parsing ownership centralized, removes a direct text/JSON boundary from the integration
test, and does not change the notebook catalog assertions.

## Validation

- `di-effect repo check quality ruff check tests/integration/examples/test_examples_index.py`
- `di-effect repo check quality ruff format --check
  tests/integration/examples/test_examples_index.py`
- `pytest -q --no-cov tests/integration/examples/test_examples_index.py`

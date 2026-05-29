## MODIFIED Requirements

### Requirement: Hosted Python Portability Lanes Stay Version-Compatible

Hosted Python portability lanes MUST bootstrap and execute with dependencies and planning behavior
that are compatible with the active matrix interpreter, and MUST reserve host-only tool failures for
the proof lanes that actually execute those tools. Hosted and local CI portability matrices MUST
cover every active Python minor from `tool.di_effect.python.min` through
`tool.di_effect.python.max`.

#### Scenario: Python 3.14 excludes disabled docformatter transitive dependencies

- GIVEN the repo-owned docformatter command skips execution on Python 3.14 and newer
- WHEN the canonical dev requirements and lock are generated
- THEN `docformatter` MUST be marked for Python `>=3.12,<3.14`
- AND its `untokenize` transitive dependency MUST be excluded from Python 3.14 installation
- AND Python 3.14 portability lanes MUST NOT need to build `untokenize`

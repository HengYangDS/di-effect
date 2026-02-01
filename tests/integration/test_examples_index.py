"""Examples index smoke tests."""

import os

import pytest


@pytest.mark.integration
def test_examples_readme_lists_files():
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    examples_dir = os.path.join(root, 'examples')
    readme_path = os.path.join(examples_dir, 'README.md')

    assert os.path.exists(readme_path)
    with open(readme_path, encoding='utf-8') as handle:
        readme = handle.read()

    for name in (
        'orchestration_minimal.py',
        'pipeline_mermaid.py',
        'data_platform_multi_sink_poc.py',
        'data_platform_db_object_store_poc.py',
        'dataframe_io_basic.py',
        'connectors_basic.py',
        'web_service_wsgi.py',
    ):
        assert name in readme
        assert os.path.exists(os.path.join(examples_dir, name))

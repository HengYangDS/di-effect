"""Tests for run command-kernel wrappers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.run import run_act
from scripts.run import run_agentic_workflow
from scripts.run import run_architecture_graphs
from scripts.run import run_bandit
from scripts.run import run_benchmarks
from scripts.run import run_ci_emulators
from scripts.run import run_ci_pipeline
from scripts.run import run_compliance_report
from scripts.run import run_daily_snapshots
from scripts.run import run_data_platform_examples
from scripts.run import run_data_platform_golden_path
from scripts.run import run_deptry
from scripts.run import run_doc_checks
from scripts.run import run_doc_checks_fast
from scripts.run import run_docker_shadow_exec
from scripts.run import run_docos_rollout
from scripts.run import run_docs
from scripts.run import run_docstr_coverage
from scripts.run import run_examples
from scripts.run import run_gitlab_ci_local
from scripts.run import run_gitleaks_local
from scripts.run import run_grimp
from scripts.run import run_ide_apply
from scripts.run import run_import_linter
from scripts.run import run_integration_stack
from scripts.run import run_integration_suite
from scripts.run import run_markdown_format
from scripts.run import run_matrix_tests
from scripts.run import run_mcp_inspector
from scripts.run import run_mermaid_layout_compare
from scripts.run import run_mermaid_render
from scripts.run import run_mutation_tests
from scripts.run import run_mypy
from scripts.run import run_openspec_container_mcp_smoke
from scripts.run import run_openspec_full_chain_drill
from scripts.run import run_package_build
from scripts.run import run_pip_audit
from scripts.run import run_planning_archive_candidate_queue_dry_run
from scripts.run import run_policy
from scripts.run import run_public_api_inventory
from scripts.run import run_pyan
from scripts.run import run_pydeps
from scripts.run import run_pyreverse
from scripts.run import run_quality_advisory_audits
from scripts.run import run_spec_toolchain_probe
from scripts.run import run_tox_docker_matrix
from scripts.run import run_ty
from scripts.run import run_vale
from scripts.run import run_work_tracking_provider
from scripts.run import run_wsgi_service
from scripts.run import run_youtrack_admin_recovery

# ============================================================================
# Test Data
# ============================================================================

RUN_CASES = (
    (
        run_agentic_workflow,
        {
            'profile': 'standard',
            'policy_mode': 'fast',
            'test_mode': 'changed-fast',
            'docs_mode': 'fast',
            'agent_id': 'agent-1',
            'agents_dir': 'var/agents',
            'autopilot_cycles': 2,
            'autopilot_interval': 5,
            'autopilot_sync_files': True,
            'bootstrap_task_from_git': False,
            'bootstrap_task_prefix': 'task',
            'bootstrap_task_title': 'Bootstrap task',
            'bootstrap_scope': 'repo',
            'bootstrap_type': 'chore',
            'bootstrap_priority': 2,
            'commit_plan': True,
            'commit_execute': False,
            'commit_push': False,
            'git_config': '.config/tooling/repo/git_config.toml',
            'work_provider': 'gitlab',
            'runtime_provider': 'control_plane',
            'require_work_provider_ready': True,
            'enforce_single_master_lock': True,
            'allow_adapter_work_provider': False,
            'mcp_profile': 'default',
            'enforce_mcp_gates': True,
            'mcp_gate_strict': False,
            'continue_on_failure': True,
            'verbose_output': True,
            'evidence_dir': 'var/evidence/agentic',
            'evidence_tag': 'agentic',
        },
        {
            'profile': 'standard',
            'policy_mode': 'fast',
            'test_mode': 'changed-fast',
            'docs_mode': 'fast',
            'agent_id': 'agent-1',
            'agents_dir': 'var/agents',
            'autopilot_cycles': 2,
            'autopilot_interval': 5,
            'autopilot_sync_files': True,
            'bootstrap_task_from_git': False,
            'bootstrap_task_prefix': 'task',
            'bootstrap_task_title': 'Bootstrap task',
            'bootstrap_scope': 'repo',
            'bootstrap_type': 'chore',
            'bootstrap_priority': 2,
            'commit_plan': True,
            'commit_execute': False,
            'commit_push': False,
            'git_config': '.config/tooling/repo/git_config.toml',
            'work_provider': 'gitlab',
            'runtime_provider': 'control_plane',
            'require_work_provider_ready': True,
            'enforce_single_master_lock': True,
            'allow_adapter_work_provider': False,
            'mcp_profile': 'default',
            'enforce_mcp_gates': True,
            'mcp_gate_strict': False,
            'continue_on_failure': True,
            'verbose_output': True,
            'evidence_dir': 'var/evidence/agentic',
            'evidence_tag': 'agentic',
        },
    ),
    (
        run_bandit,
        {
            'targets': [Path('packages/demo')],
            'config': Path('pyproject.toml'),
            'output': Path('var/bandit.json'),
            'format': 'json',
        },
        {
            'targets': [Path('packages/demo')],
            'config': Path('pyproject.toml'),
            'output': Path('var/bandit.json'),
            'format': 'json',
        },
    ),
    (
        run_benchmarks,
        {
            'output': Path('var/benchmarks.json'),
            'pytest_args': ['-k', 'bench'],
            'benchmark_only': True,
            'print_only': True,
        },
        {
            'output': Path('var/benchmarks.json'),
            'pytest_args': ['-k', 'bench'],
            'benchmark_only': True,
            'print_only': True,
        },
    ),
    (
        run_ci_pipeline,
        {
            'mode': 'fast',
            'check_hosted_templates': True,
            'auto_optimize_docs': True,
            'auto_fix_cross_platform': False,
            'auto_discover_refactor_opportunities': True,
            'auto_sync_refactor_tasks': True,
            'auto_discover_skill_opportunities': False,
            'auto_sync_skill_tasks': False,
            'hosted_templates_require_present': True,
            'skip_template_check': False,
            'skip_docs_opportunity_scan': False,
            'skip_cross_platform_autofix': True,
            'skip_refactor_opportunity_scan': False,
            'skip_refactor_task_sync': False,
            'skip_skill_opportunity_scan': True,
            'skip_skill_task_sync': True,
            'skip_hosted_ci_lint': False,
            'skip_pre_commit': True,
            'skip_policy': False,
            'skip_tests': True,
        },
        {
            'mode': 'fast',
            'check_hosted_templates': True,
            'auto_optimize_docs': True,
            'auto_fix_cross_platform': False,
            'auto_discover_refactor_opportunities': True,
            'auto_sync_refactor_tasks': True,
            'auto_discover_skill_opportunities': False,
            'auto_sync_skill_tasks': False,
            'hosted_templates_require_present': True,
            'skip_template_check': False,
            'skip_docs_opportunity_scan': False,
            'skip_cross_platform_autofix': True,
            'skip_refactor_opportunity_scan': False,
            'skip_refactor_task_sync': False,
            'skip_skill_opportunity_scan': True,
            'skip_skill_task_sync': True,
            'skip_hosted_ci_lint': False,
            'skip_pre_commit': True,
            'skip_policy': False,
            'skip_tests': True,
        },
    ),
    (
        run_deptry,
        {
            'package': ['di-effect-core'],
            'changed_only': True,
            'base': 'origin/dev',
            'head': 'HEAD',
        },
        {
            'package': ['di-effect-core'],
            'changed_only': True,
            'base': 'origin/dev',
            'head': 'HEAD',
        },
    ),
    (
        run_docs,
        {
            'builder': 'dirhtml',
            'source_dir': 'docs',
            'output_dir': 'var/docs/html',
            'doctree_dir': 'var/docs/doctrees',
            'copy_source': True,
            'no_ssot_counts': True,
            'verbose_output': True,
            'evidence_dir': 'var/evidence/docs',
            'evidence_tag': 'smoke',
        },
        {
            'builder': 'dirhtml',
            'source_dir': 'docs',
            'output_dir': 'var/docs/html',
            'doctree_dir': 'var/docs/doctrees',
            'copy_source': True,
            'copy_source_is_default': True,
            'no_ssot_counts': True,
            'verbose_output': True,
            'evidence_dir': 'var/evidence/docs',
            'evidence_tag': 'smoke',
        },
    ),
    (
        run_docker_shadow_exec,
        {
            'service': 'gate-dev',
            'shadow_root': '/tmp/di-effect-shadow',
            'sync_back': 'worktree',
            'prepare_only': False,
            'cleanup_only': True,
            'reuse_shadow_root': True,
            'refresh_shadow_root': False,
            'env_entries': ['A=B'],
        },
        {
            'service': 'gate-dev',
            'shadow_root': '/tmp/di-effect-shadow',
            'sync_back': 'worktree',
            'prepare_only': False,
            'cleanup_only': True,
            'reuse_shadow_root': True,
            'refresh_shadow_root': False,
            'env_entries': ['A=B'],
            'command': [],
        },
    ),
    (
        run_doc_checks,
        {
            'markdown_root': 'docs',
            'mermaid_jobs': 4,
            'mermaid_cache': True,
            'mermaid_config': '.config/lint/markdown/mermaid.json',
            'doc_jobs': 2,
            'skip_ssot': True,
            'skip_docs_linkcheck': False,
            'docs_linkcheck_output': 'var/artifacts/docs/linkcheck',
            'verbose_output': True,
            'paths': [Path('docs/readme.md')],
            'evidence_dir': 'var/evidence/doc-checks',
            'evidence_tag': 'smoke',
        },
        {
            'markdown_root': 'docs',
            'mermaid_jobs': 4,
            'mermaid_cache': True,
            'mermaid_config': '.config/lint/markdown/mermaid.json',
            'doc_jobs': 2,
            'skip_ssot': True,
            'skip_docs_linkcheck': False,
            'docs_linkcheck_output': 'var/artifacts/docs/linkcheck',
            'verbose_output': True,
            'paths': [Path('docs/readme.md')],
            'evidence_dir': 'var/evidence/doc-checks',
            'evidence_tag': 'smoke',
        },
    ),
    (
        run_doc_checks_fast,
        {
            'paths': [Path('docs/readme.md')],
            'base': 'origin/dev',
            'head': 'HEAD',
            'doc_jobs': 2,
            'jobs': 4,
            'mermaid_jobs': 3,
            'mermaid_cache': True,
            'mermaid_config': '.config/lint/markdown/mermaid.json',
            'auto_optimize': True,
        },
        {
            'paths': [Path('docs/readme.md')],
            'base': 'origin/dev',
            'head': 'HEAD',
            'doc_jobs': 2,
            'jobs': 4,
            'mermaid_jobs': 3,
            'mermaid_cache': True,
            'mermaid_config': '.config/lint/markdown/mermaid.json',
            'auto_optimize': True,
        },
    ),
    (
        run_examples,
        {
            'verbose_output': True,
            'evidence_dir': 'var/examples',
            'evidence_tag': 'smoke',
        },
        {
            'verbose_output': True,
            'evidence_dir': 'var/examples',
            'evidence_tag': 'smoke',
        },
    ),
    (
        run_gitleaks_local,
        {'skip_pre_commit': True},
        {'skip_pre_commit': True},
    ),
    (
        run_grimp,
        {
            'packages': ['di_effect_core'],
            'output': Path('var/grimp.json'),
            'include_external': True,
            'include_type_checking': True,
            'cache': False,
            'cache_dir': Path('var/cache/grimp'),
            'mermaid': Path('var/grimp.mmd'),
            'graphviz': Path('var/grimp.dot'),
        },
        {
            'packages': ['di_effect_core'],
            'output': Path('var/grimp.json'),
            'include_external': True,
            'include_type_checking': True,
            'cache': False,
            'cache_dir': Path('var/cache/grimp'),
            'mermaid': Path('var/grimp.mmd'),
            'graphviz': Path('var/grimp.dot'),
        },
    ),
    (
        run_import_linter,
        {
            'config': Path('importlinter.ini'),
            'contract': ['public-api'],
            'cache_dir': Path('var/cache/import-linter'),
            'cache': False,
        },
        {
            'config': Path('importlinter.ini'),
            'contract': ['public-api'],
            'cache_dir': Path('var/cache/import-linter'),
            'cache': False,
        },
    ),
    (
        run_matrix_tests,
        {
            'python311': '/usr/bin/python3.11',
            'envlist': 'py311',
            'pytest_args': ['-k', 'core'],
            'verbose_output': True,
            'skip_registry_sync': True,
            'allure': False,
            'reports_dir': 'var/reports/tests/matrix',
            'allure_single_file': True,
            'stop_on_failure': True,
            'continue_on_missing': False,
            'no_coverage': True,
            'workers': 2,
            'maxfail': 1,
            'durations': 10,
            'fast': True,
            'cov_fail_under': 95.0,
            'cov_epsilon': 0.1,
            'no_cov_fail': False,
            'env_file': '.config/env/integration/.env.local',
            'no_env_file': True,
            'bootstrap': False,
            '_bootstrap_requirements': '.config/requirements/requirements-dev.txt',
            'evidence_dir': 'var/evidence/matrix',
            'evidence_tag': 'smoke',
        },
        {
            'python311': '/usr/bin/python3.11',
            'envlist': 'py311',
            'pytest_args': ['-k', 'core'],
            'verbose_output': True,
            'skip_registry_sync': True,
            'allure': False,
            'reports_dir': 'var/reports/tests/matrix',
            'allure_single_file': True,
            'stop_on_failure': True,
            'continue_on_missing': False,
            'no_coverage': True,
            'workers': 2,
            'maxfail': 1,
            'durations': 10,
            'fast': True,
            'cov_fail_under': 95.0,
            'cov_epsilon': 0.1,
            'no_cov_fail': False,
            'env_file': '.config/env/integration/.env.local',
            'no_env_file': True,
            'bootstrap': False,
            '_bootstrap_requirements': '.config/requirements/requirements-dev.txt',
            'evidence_dir': 'var/evidence/matrix',
            'evidence_tag': 'smoke',
            'remainder': [],
        },
    ),
    (
        run_mypy,
        {
            'paths': [Path('packages/demo.py')],
            'daemon': False,
        },
        {
            'paths': [Path('packages/demo.py')],
            'daemon': False,
        },
    ),
    (
        run_openspec_container_mcp_smoke,
        {
            'report_json': 'var/artifacts/openspec/report.json',
            'service': 'openspec',
        },
        {
            'report_json': 'var/artifacts/openspec/report.json',
            'service': 'openspec',
        },
    ),
    (
        run_openspec_full_chain_drill,
        {
            'output_json': 'var/artifacts/openspec/full_chain.json',
            'output_markdown': 'var/artifacts/openspec/full_chain.md',
            'timeout_seconds': 30,
            'continue_on_failure': True,
        },
        {
            'output_json': 'var/artifacts/openspec/full_chain.json',
            'output_markdown': 'var/artifacts/openspec/full_chain.md',
            'timeout_seconds': 30,
            'continue_on_failure': True,
        },
    ),
    (
        run_pip_audit,
        {
            'requirements': [Path('requirements.txt')],
            'output': Path('var/pip-audit.json'),
            'format': 'json',
            'no_deps': True,
            'service': 'web',
            'timeout': 60,
            'cache_dir': Path('var/cache/pip-audit'),
            'progress_spinner': 'off',
            'changed_only': True,
            'base': 'origin/dev',
            'head': 'HEAD',
        },
        {
            'requirements': [Path('requirements.txt')],
            'output': Path('var/pip-audit.json'),
            'format': 'json',
            'no_deps': True,
            'service': 'web',
            'timeout': 60,
            'cache_dir': Path('var/cache/pip-audit'),
            'progress_spinner': 'off',
            'changed_only': True,
            'base': 'origin/dev',
            'head': 'HEAD',
        },
    ),
    (
        run_planning_archive_candidate_queue_dry_run,
        {
            'run_gates': True,
            'continue_on_failure': True,
            'report_json': 'var/artifacts/planning/archive_queue.json',
        },
        {
            'run_gates': True,
            'continue_on_failure': True,
            'report_json': 'var/artifacts/planning/archive_queue.json',
        },
    ),
    (
        run_policy,
        {
            'verbose_output': True,
            'evidence_dir': 'var/evidence/policy',
            'evidence_tag': 'policy',
            'list_gates': False,
            'list_json': False,
            'list_verbose': True,
            'policy_mode': 'fast',
            'fast': True,
            'changed_only': True,
            'base': 'origin/dev',
            'head': 'HEAD',
            'docs_changed_only': True,
            'mypy_changed_only': False,
            'cli_changed_only': True,
            'mermaid_jobs': 4,
            'mermaid_cache': True,
            'mermaid_config': '.config/lint/markdown/mermaid.json',
        },
        {
            'verbose_output': True,
            'evidence_dir': 'var/evidence/policy',
            'evidence_tag': 'policy',
            'list_gates': False,
            'list_json': False,
            'list_verbose': True,
            'policy_mode': 'fast',
            'fast': True,
            'changed_only': True,
            'base': 'origin/dev',
            'head': 'HEAD',
            'docs_changed_only': True,
            'mypy_changed_only': False,
            'cli_changed_only': True,
            'mermaid_jobs': 4,
            'mermaid_cache': True,
            'mermaid_config': '.config/lint/markdown/mermaid.json',
        },
    ),
    (
        run_public_api_inventory,
        {
            'targets': [Path('packages')],
            'output': Path('var/public_api.json'),
            'changed_only': True,
            'base': 'origin/dev',
            'head': 'HEAD',
        },
        {
            'targets': [Path('packages')],
            'output': Path('var/public_api.json'),
            'changed_only': True,
            'base': 'origin/dev',
            'head': 'HEAD',
        },
    ),
    (
        run_pyan,
        {
            'targets': [Path('packages/demo.py')],
            'output': Path('var/pyan.dot'),
            'format': 'dot',
            'uses': True,
            'defines': True,
            'grouped': True,
            'colored': False,
            'annotated': True,
            'exclude': ['tests/*'],
        },
        {
            'targets': [Path('packages/demo.py')],
            'output': Path('var/pyan.dot'),
            'format': 'dot',
            'uses': True,
            'defines': True,
            'grouped': True,
            'colored': False,
            'annotated': True,
            'exclude': ['tests/*'],
        },
    ),
    (
        run_pydeps,
        {
            'targets': ['di_effect_demo'],
            'dot_output': Path('var/pydeps.dot'),
            'no_output': True,
            'no_show': True,
            'pylib': True,
            'max_bacon': 2,
            'max_module_depth': 3,
        },
        {
            'targets': ['di_effect_demo'],
            'dot_output': Path('var/pydeps.dot'),
            'no_output': True,
            'no_show': True,
            'pylib': True,
            'max_bacon': 2,
            'max_module_depth': 3,
        },
    ),
    (
        run_pyreverse,
        {
            'packages': ['di_effect_demo'],
            'output_dir': Path('var/pyreverse'),
            'project': 'di-effect',
            'format': 'puml',
        },
        {
            'packages': ['di_effect_demo'],
            'output_dir': Path('var/pyreverse'),
            'project': 'di-effect',
            'format': 'puml',
        },
    ),
    (
        run_spec_toolchain_probe,
        {
            'continue_on_failure': True,
            'report_json': 'var/artifacts/openspec/probe.json',
            'command_timeout_seconds': 30,
        },
        {
            'continue_on_failure': True,
            'report_json': 'var/artifacts/openspec/probe.json',
            'command_timeout_seconds': 30,
        },
    ),
    (
        run_ty,
        {
            'paths': [Path('packages/demo.py')],
            'baseline': 'var/baselines/ty.json',
            'refresh_baseline': True,
            'fail_on_new': True,
        },
        {
            'paths': [Path('packages/demo.py')],
            'baseline': 'var/baselines/ty.json',
            'refresh_baseline': True,
            'fail_on_new': True,
        },
    ),
    (
        run_vale,
        {
            'paths': [Path('docs/readme.md')],
            'config': '.vale.ini',
            'baseline': 'var/baselines/vale.json',
            'refresh_baseline': True,
            'include_ssot': False,
            'changed_only': True,
            'base': 'origin/dev',
            'head': 'HEAD',
        },
        {
            'paths': [Path('docs/readme.md')],
            'config': '.vale.ini',
            'baseline': 'var/baselines/vale.json',
            'refresh_baseline': True,
            'include_ssot': False,
            'changed_only': True,
            'base': 'origin/dev',
            'head': 'HEAD',
        },
    ),
    (
        run_docos_rollout,
        {
            'mode': 'check',
            'from_batch': 'baseline',
            'to_batch': 'cleanup',
            'defaults': '.config/tooling/docs/docos_defaults.toml',
            'non_interactive': True,
            'with_cleanup': False,
            'fail_fast': False,
            'report_root': 'var/reports/docos',
            'contracts_warn_only': False,
            'uniqueness_warn_only': True,
            'uniqueness_threshold': 0.9,
            'quality_root': 'docs',
        },
        {
            'mode': 'check',
            'from_batch': 'baseline',
            'to_batch': 'cleanup',
            'defaults': '.config/tooling/docs/docos_defaults.toml',
            'non_interactive': True,
            'with_cleanup': False,
            'fail_fast': False,
            'report_root': 'var/reports/docos',
            'contracts_warn_only': False,
            'uniqueness_warn_only': True,
            'uniqueness_threshold': 0.9,
            'quality_root': 'docs',
        },
    ),
    (
        run_mcp_inspector,
        {
            'repo_root_path': '.',
            'profile': 'default',
            'shared_config': 'var/mcp/shared.json',
            'skip_shared': True,
            'python_cmd': 'python3',
            'mcp_python': 'python3',
            'ensure_venv_flag': True,
            'strict': False,
            'smoke': True,
            'timeout': 15,
            'servers': 'openspec,filesystem',
            'inspector': False,
            'inspector_package': '@modelcontextprotocol/inspector',
            'inspector_timeout': 120,
            'output_path': 'var/mcp/rendered.json',
            'keep_rendered': True,
        },
        {
            'repo_root_path': '.',
            'profile': 'default',
            'shared_config': 'var/mcp/shared.json',
            'skip_shared': True,
            'python_cmd': 'python3',
            'mcp_python': 'python3',
            'ensure_venv_flag': True,
            'strict': False,
            'smoke': True,
            'timeout': 15,
            'servers': 'openspec,filesystem',
            'inspector': False,
            'inspector_package': '@modelcontextprotocol/inspector',
            'inspector_timeout': 120,
            'output_path': 'var/mcp/rendered.json',
            'keep_rendered': True,
        },
    ),
    (
        run_architecture_graphs,
        {
            'package': 'di_effect_core',
            'source': Path('packages/di-effect-core/src'),
            'likec4_dir': Path('tools/likec4/models'),
            'likec4_outdir': Path('var/artifacts/diagrams/likec4'),
            'summary': Path('var/reports/architecture/graph-summary.json'),
            'continue_on_error': True,
            'changed_only': True,
            'base': 'origin/dev',
            'head': 'HEAD',
            'skip_likec4': True,
            'skip_import_linter': True,
            'skip_grimp': True,
            'skip_pydeps': True,
            'skip_pyan': True,
            'skip_pyreverse': True,
        },
        {
            'package': 'di_effect_core',
            'source': Path('packages/di-effect-core/src'),
            'likec4_dir': Path('tools/likec4/models'),
            'likec4_outdir': Path('var/artifacts/diagrams/likec4'),
            'summary': Path('var/reports/architecture/graph-summary.json'),
            'continue_on_error': True,
            'changed_only': True,
            'base': 'origin/dev',
            'head': 'HEAD',
            'skip_likec4': True,
            'skip_import_linter': True,
            'skip_grimp': True,
            'skip_pydeps': True,
            'skip_pyan': True,
            'skip_pyreverse': True,
        },
    ),
    (
        run_work_tracking_provider,
        {
            'provider': 'gitlab',
            'require_ready': True,
            'require_runtime': True,
            'runtime_timeout': 30.0,
            'enforce_single_master': False,
            'allow_adapter_mode': True,
            'mcp_profile': 'default',
            'env_file': '.config/env/tools/.env.tools.local',
            'no_env_file': True,
            'use_mcp_auth_token_fallback': False,
            'json_output': True,
        },
        {
            'provider': 'gitlab',
            'require_ready': True,
            'require_runtime': True,
            'runtime_timeout': 30.0,
            'enforce_single_master': False,
            'allow_adapter_mode': True,
            'mcp_profile': 'default',
            'env_file': '.config/env/tools/.env.tools.local',
            'no_env_file': True,
            'use_mcp_auth_token_fallback': False,
            'json_output': True,
        },
    ),
    (
        run_youtrack_admin_recovery,
        {
            'target_login': 'admin',
            'display_name': 'Administrator',
            'user_id': '42',
            'password': 'secret',
            'password_env': 'DI_EFFECT_YOUTRACK_ADMIN_PASSWORD',
            'clear_profile_email': False,
            'prune_extra_details': False,
            'apply': True,
            'timeout_seconds': 45,
            'env_file': '.config/env/tools/.env.tools.local',
            'no_env_file': True,
            'output_json': 'var/artifacts/work_tracking/youtrack_admin_recovery.json',
            'use_mcp_auth_token_fallback': False,
        },
        {
            'target_login': 'admin',
            'display_name': 'Administrator',
            'user_id': '42',
            'password': 'secret',
            'password_env': 'DI_EFFECT_YOUTRACK_ADMIN_PASSWORD',
            'clear_profile_email': False,
            'prune_extra_details': False,
            'apply': True,
            'timeout_seconds': 45,
            'env_file': '.config/env/tools/.env.tools.local',
            'no_env_file': True,
            'output_json': 'var/artifacts/work_tracking/youtrack_admin_recovery.json',
            'use_mcp_auth_token_fallback': False,
        },
    ),
    (
        run_docstr_coverage,
        {
            'paths': [Path('packages/demo.py')],
            'config': Path('docstr-coverage.yaml'),
            'output': Path('var/reports/quality/docstr-coverage.txt'),
        },
        {
            'paths': [Path('packages/demo.py')],
            'config': Path('docstr-coverage.yaml'),
            'output': Path('var/reports/quality/docstr-coverage.txt'),
        },
    ),
    (
        run_mutation_tests,
        {
            'paths': ['packages/di_effect_core'],
            'runner': 'python -m pytest tests/unit/di_effect_core',
            'evidence_dir': 'var/evidence/mutation',
            'evidence_tag': 'smoke',
        },
        {
            'paths': ['packages/di_effect_core'],
            'runner': 'python -m pytest tests/unit/di_effect_core',
            'evidence_dir': 'var/evidence/mutation',
            'evidence_tag': 'smoke',
        },
    ),
    (
        run_ide_apply,
        {
            'check': True,
            'ide_dir': '.idea',
            'ruff_mode': 'fix',
            'ruff_path': '/usr/bin/ruff',
            'mypy_path': '/usr/bin/mypy',
            'run_on_save': True,
            'no_run_on_save': False,
        },
        {
            'check': True,
            'ide_dir': '.idea',
            'ruff_mode': 'fix',
            'ruff_path': '/usr/bin/ruff',
            'mypy_path': '/usr/bin/mypy',
            'run_on_save': True,
            'no_run_on_save': False,
        },
    ),
    (
        run_quality_advisory_audits,
        {
            'warn_only': False,
            'diff_coverage_json': 'var/reports/coverage.json',
        },
        {
            'warn_only': False,
            'diff_coverage_json': 'var/reports/coverage.json',
        },
    ),
    (
        run_act,
        {
            'event': 'pull_request',
            'workflow': '.config/ci/act.local.yml',
            'job': 'tests',
            'dry_run': True,
            'verbose': True,
            'actor': 'bot',
            'pull': True,
            'platform_image': 'ubuntu-latest=ghcr.io/catthehacker/ubuntu:act-latest',
            'extra_args': ['--secret', 'TOKEN=demo'],
        },
        {
            'event': 'pull_request',
            'workflow': '.config/ci/act.local.yml',
            'job': 'tests',
            'dry_run': True,
            'verbose': True,
            'actor': 'bot',
            'pull': True,
            'platform_image': 'ubuntu-latest=ghcr.io/catthehacker/ubuntu:act-latest',
            'extra_args': ['--secret', 'TOKEN=demo'],
        },
    ),
    (
        run_gitlab_ci_local,
        {
            'pipeline_file': '.config/ci/gitlab-ci.local.yml',
            'job': 'tests',
            'list_jobs': True,
            'dry_run': True,
            'extra_args': ['--variable', 'A=B'],
            'validate_backend': 'auto',
            'validate_dry_run': True,
            'validate_include_jobs': True,
            'validate_ref': 'origin/dev',
            'validate_extra_args': ['--trace'],
        },
        {
            'pipeline_file': '.config/ci/gitlab-ci.local.yml',
            'job': 'tests',
            'list_jobs': True,
            'dry_run': True,
            'extra_args': ['--variable', 'A=B'],
            'validate_backend': 'auto',
            'validate_dry_run': True,
            'validate_include_jobs': True,
            'validate_ref': 'origin/dev',
            'validate_extra_args': ['--trace'],
        },
    ),
    (
        run_package_build,
        {
            'package': ['di-effect-core'],
            'out_dir': 'var/artifacts/packages',
            'clean': False,
            'sdist': True,
            'wheel': False,
            'no_isolation': True,
        },
        {
            'package': ['di-effect-core'],
            'out_dir': 'var/artifacts/packages',
            'clean': False,
            'sdist': True,
            'wheel': False,
            'no_isolation': True,
        },
    ),
    (
        run_markdown_format,
        {
            'paths': [Path('docs/readme.md')],
            'check': True,
            'include_ssot': False,
            'mdformat_config': '.config/mdformat',
            'verbose_output': True,
            'cache': True,
            'cache_path': 'var/cache/mdformat.json',
            'evidence_dir': 'var/evidence/markdown-format',
            'evidence_tag': 'smoke',
        },
        {
            'paths': [Path('docs/readme.md')],
            'check': True,
            'include_ssot': False,
            'mdformat_config': '.config/mdformat',
            'verbose_output': True,
            'cache': True,
            'cache_path': 'var/cache/mdformat.json',
            'evidence_dir': 'var/evidence/markdown-format',
            'evidence_tag': 'smoke',
        },
    ),
    (
        run_mermaid_layout_compare,
        {
            'root': 'docs',
            'base_config': '.config/lint/markdown/mermaid.json',
            'output_root': 'var/artifacts/docs/mermaid-compare',
            'renderer_a': 'dagre',
            'renderer_b': 'elk',
            'jobs': 4,
            'cache': True,
            'forbid_legacy_neutral_theme': False,
            'strip_default_renderer': False,
            'paths': [Path('docs/readme.md')],
        },
        {
            'root': 'docs',
            'base_config': '.config/lint/markdown/mermaid.json',
            'output_root': 'var/artifacts/docs/mermaid-compare',
            'renderer_a': 'dagre',
            'renderer_b': 'elk',
            'jobs': 4,
            'cache': True,
            'forbid_legacy_neutral_theme': False,
            'strip_default_renderer': False,
            'paths': [Path('docs/readme.md')],
        },
    ),
    (
        run_compliance_report,
        {
            'output': Path('var/reports/compliance/format-compliance.json'),
            'check': True,
            'evidence_dir': 'var/evidence/compliance',
            'evidence_tag': None,
        },
        {
            'output': Path('var/reports/compliance/format-compliance.json'),
            'check': True,
            'evidence_dir': 'var/evidence/compliance',
            'evidence_tag': None,
        },
    ),
    (
        run_ci_emulators,
        {
            'mode': 'both',
            'act_event': 'pull_request',
            'act_workflow': '.config/ci/act.local.yml',
            'act_job': 'tests',
            'act_verbose': True,
            'act_pull': True,
            'act_dry_run': True,
            'act_actor': 'bot',
            'act_platform_image': 'ubuntu-latest=ghcr.io/catthehacker/ubuntu:act-latest',
            'gitlab_pipeline_file': '.config/ci/gitlab-ci.local.yml',
            'gitlab_job': 'lint',
            'gitlab_list_jobs': True,
            'gitlab_dry_run': True,
            'act_extra_args': ['--secret', 'TOKEN=demo'],
            'gitlab_extra_args': ['--variable', 'A=B'],
        },
        {
            'mode': 'both',
            'act_event': 'pull_request',
            'act_workflow': '.config/ci/act.local.yml',
            'act_job': 'tests',
            'act_verbose': True,
            'act_pull': True,
            'act_dry_run': True,
            'act_actor': 'bot',
            'act_platform_image': 'ubuntu-latest=ghcr.io/catthehacker/ubuntu:act-latest',
            'gitlab_pipeline_file': '.config/ci/gitlab-ci.local.yml',
            'gitlab_job': 'lint',
            'gitlab_list_jobs': True,
            'gitlab_dry_run': True,
            'act_extra_args': ['--secret', 'TOKEN=demo'],
            'gitlab_extra_args': ['--variable', 'A=B'],
        },
    ),
    (
        run_tox_docker_matrix,
        {
            'versions': '3.11,3.12',
            'report_path': 'var/reports/tests/tox_docker_matrix_report.json',
            'pip_cache_dir': 'var/cache/pip/tox-docker-matrix',
            'stop_on_failure': True,
            'pull': True,
            'timeout_seconds': 1200,
            'tox_extra_args': ['--', '--maxfail', '1'],
            'require_full_supported_set': False,
        },
        {
            'versions': '3.11,3.12',
            'report_path': 'var/reports/tests/tox_docker_matrix_report.json',
            'pip_cache_dir': 'var/cache/pip/tox-docker-matrix',
            'stop_on_failure': True,
            'pull': True,
            'timeout_seconds': 1200,
            'tox_extra_args': ['--', '--maxfail', '1'],
            'require_full_supported_set': False,
        },
    ),
    (
        run_mermaid_render,
        {
            'root': 'docs',
            'jobs': 4,
            'cache': True,
            'mermaid_config': '.config/lint/markdown/mermaid.json',
            'paths': [Path('docs/readme.md')],
        },
        {
            'root': 'docs',
            'jobs': 4,
            'cache': True,
            'mermaid_config': '.config/lint/markdown/mermaid.json',
            'paths': [Path('docs/readme.md')],
        },
    ),
    (
        run_data_platform_examples,
        {
            'include_e2e': True,
            'verbose_output': True,
            'env_file': '.config/env/integration/.env.local',
            'evidence_dir': 'var/evidence/data-platform-examples',
            'evidence_tag': 'smoke',
        },
        {
            'include_e2e': True,
            'verbose_output': True,
            'env_file': '.config/env/integration/.env.local',
            'evidence_dir': 'var/evidence/data-platform-examples',
            'evidence_tag': 'smoke',
        },
    ),
    (
        run_data_platform_golden_path,
        {
            'artifacts_dir': 'var/artifacts/golden-path',
            'run_id': 'demo_run',
            'clean': True,
            'verbose_output': True,
            'evidence_dir': None,
            'evidence_tag': None,
        },
        {
            'artifacts_dir': 'var/artifacts/golden-path',
            'run_id': 'demo_run',
            'clean': True,
            'verbose_output': True,
            'evidence_dir': None,
            'evidence_tag': None,
        },
    ),
    (
        run_daily_snapshots,
        {
            'snapshot_id': 'snap_001',
            'skip_policy': False,
            'include_work_tracking_ops_cycle': True,
            'work_tracking_source_provider': 'youtrack',
            'work_tracking_target_provider': 'gitlab',
            'work_tracking_run_master_switch_snapshot': False,
            'skip_golden_path': False,
            'include_examples': True,
            'include_e2e': False,
            'env_file': '.config/env/tools/.env.tools.local',
            'artifacts_dir': 'var/artifacts/golden-path',
            'continue_on_failure': True,
            'verbose_output': True,
            'evidence_dir': 'var/evidence/daily-snapshots',
            'evidence_tag': 'daily',
        },
        {
            'snapshot_id': 'snap_001',
            'skip_policy': False,
            'include_work_tracking_ops_cycle': True,
            'work_tracking_source_provider': 'youtrack',
            'work_tracking_target_provider': 'gitlab',
            'work_tracking_run_master_switch_snapshot': False,
            'skip_golden_path': False,
            'include_examples': True,
            'include_e2e': False,
            'env_file': '.config/env/tools/.env.tools.local',
            'artifacts_dir': 'var/artifacts/golden-path',
            'continue_on_failure': True,
            'verbose_output': True,
            'evidence_dir': 'var/evidence/daily-snapshots',
            'evidence_tag': 'daily',
        },
    ),
    (
        run_integration_suite,
        {
            'env_file': '.config/env/integration/.env.local',
            'compose_file': 'tools/autonomy/docker-compose.integration.yml',
            'profile': 'heavy',
            'parallel_limit': '2',
            'no_docker': True,
            'wait_timeout': 30,
            'pytest_args': ['tests/integration/test_connectors_integration.py'],
            'evidence_dir': 'var/evidence/integration-suite',
            'evidence_tag': 'smoke',
        },
        {
            'env_file': '.config/env/integration/.env.local',
            'compose_file': 'tools/autonomy/docker-compose.integration.yml',
            'profile': 'heavy',
            'parallel_limit': '2',
            'no_docker': True,
            'wait_timeout': 30,
            'pytest_args': ['tests/integration/test_connectors_integration.py'],
            'evidence_dir': 'var/evidence/integration-suite',
            'evidence_tag': 'smoke',
        },
    ),
    (
        run_wsgi_service,
        {
            'host': '127.0.0.1',
            'port': 8080,
            'smoke_test': True,
            'timeout': 5.0,
            'evidence_dir': None,
            'evidence_tag': None,
        },
        {
            'host': '127.0.0.1',
            'port': 8080,
            'smoke_test': True,
            'timeout': 5.0,
            'evidence_dir': None,
            'evidence_tag': None,
        },
    ),
    (
        run_integration_stack,
        {
            'action': 'up',
            'env_file': '.config/env/integration/.env.local',
            'compose_file': 'tools/autonomy/docker-compose.integration.yml',
            'profile': 'heavy',
            'parallel_limit': '2',
            'tail': '100',
            'auto_down': True,
            'evidence_dir': None,
            'evidence_tag': None,
        },
        {
            'action': 'up',
            'env_file': '.config/env/integration/.env.local',
            'compose_file': 'tools/autonomy/docker-compose.integration.yml',
            'profile': 'heavy',
            'parallel_limit': '2',
            'tail': '100',
            'auto_down': True,
            'evidence_dir': None,
            'evidence_tag': None,
        },
    ),
)

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize(('module', 'run_kwargs', 'expected_fields'), RUN_CASES)
def test_run_prepares_cli_args_before_dispatch(
    monkeypatch,
    module,
    run_kwargs: dict,
    expected_fields: dict,
) -> None:
    calls = {}
    ctx = SimpleNamespace(args=[])

    def _fake_prepare_cli_args(ctx_value, **kwargs):
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        applied_attr = kwargs.get('applied_attr')
        payload = {
            key: value
            for key, value in kwargs.items()
            if key
            not in {'config_path', 'config_section', 'log_json', 'script_path', 'applied_attr'}
        }
        args = SimpleNamespace(**payload)
        if applied_attr:
            setattr(args, applied_attr, {})
        return args

    def _fake_run(*args, **kwargs):
        calls['run_args'] = args[0]
        calls['run_call_kwargs'] = kwargs
        return 17

    monkeypatch.setattr(module, 'prepare_cli_args', _fake_prepare_cli_args)
    monkeypatch.setattr(module, '_run', _fake_run)

    code = module.run(
        ctx=ctx,
        config_path='config.toml',
        config_section='tools.run',
        log_json=True,
        **run_kwargs,
    )

    assert code == 17
    assert calls['ctx'] is ctx
    assert calls['prepare_kwargs']['config_path'] == 'config.toml'
    assert calls['prepare_kwargs']['config_section'] == 'tools.run'
    assert calls['prepare_kwargs']['log_json'] is True
    assert calls['prepare_kwargs']['script_path'] == Path(module.__file__)
    for field, value in expected_fields.items():
        assert getattr(calls['run_args'], field) == value


def test_run_docs_marks_config_copy_source_as_non_default(monkeypatch) -> None:
    captured = {}

    monkeypatch.setattr(
        run_docs,
        'prepare_cli_args',
        lambda *_args, **_kwargs: SimpleNamespace(
            builder='html',
            source_dir='docs',
            output_dir='var/docs/html',
            doctree_dir='var/docs/doctrees',
            copy_source=True,
            copy_source_is_default=True,
            no_ssot_counts=False,
            verbose_output=False,
            evidence_dir=None,
            evidence_tag=None,
            applied_sources={'copy_source': 'file'},
        ),
    )
    monkeypatch.setattr(
        run_docs,
        '_run',
        lambda args: captured.update({'args': args}) or 0,
    )

    exit_code = run_docs.run(
        ctx=None,
        builder='html',
        source_dir='docs',
        output_dir='var/docs/html',
        doctree_dir='var/docs/doctrees',
        copy_source=True,
        no_ssot_counts=False,
        verbose_output=False,
        evidence_dir=None,
        evidence_tag=None,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 0
    assert captured['args'].copy_source_is_default is False


@pytest.mark.parametrize('module', tuple(case[0] for case in RUN_CASES))
def test_main_delegates_to_run_app(monkeypatch, module) -> None:
    monkeypatch.setattr(module, 'run_app', lambda app: 9)

    assert module.main() == 9

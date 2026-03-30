"""Tests for usage/help output governance in check scripts."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_doc_redirect_mapping_duplication
from scripts.checks import check_ini_syntax
from scripts.checks import check_non_semantic_naming
from scripts.checks import check_package_init_boundaries
from scripts.checks import check_section_headers
from scripts.checks import check_semantic_identifier_review

# ============================================================================
# Helpers
# ============================================================================


def _usage_report_kwargs(title: str, usage: str, description: str) -> dict:
    return {
        'report_type': 'check_usage',
        'report_title': title,
        'report_sections': [
            {'title': 'Usage', 'body': [usage]},
            {'title': 'Purpose', 'body': [description]},
        ],
    }


# ============================================================================
# Tests
# ============================================================================


def test_reporting_public_usage_aliases_match_internal_behavior(monkeypatch):
    reports = []

    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    rendered = reporting_module.render_check_usage(
        'INI syntax',
        usage='python -m scripts.checks.check_ini_syntax [PATH ...]',
        description='Validate INI/CFG syntax for repo files or provided paths.',
    )
    reporting_module.emit_check_usage(
        'INI syntax',
        usage='python -m scripts.checks.check_ini_syntax [PATH ...]',
        description='Validate INI/CFG syntax for repo files or provided paths.',
    )

    assert rendered == (
        'INI syntax\n'
        '==========\n'
        '\n'
        'Usage\n'
        '  python -m scripts.checks.check_ini_syntax [PATH ...]\n'
        '\n'
        'Purpose\n'
        '  Validate INI/CFG syntax for repo files or provided paths.'
    )
    assert reports == [
        (
            rendered,
            _usage_report_kwargs(
                'INI syntax',
                'python -m scripts.checks.check_ini_syntax [PATH ...]',
                'Validate INI/CFG syntax for repo files or provided paths.',
            ),
        )
    ]


def test_doc_redirect_mapping_duplication_emits_usage_report_on_help(monkeypatch):
    reports = []

    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    _args, exit_code = check_doc_redirect_mapping_duplication._parse_args(['--help'])  # noqa: SLF001

    assert exit_code == 0
    assert reports == [
        (
            reporting_module.render_check_usage(
                'Doc redirect mapping duplication',
                usage=(
                    'python -m scripts.checks.check_doc_redirect_mapping_duplication '
                    '[--changed-only] [--base REF] [--head REF] [--redirects PATH] [PATH ...]'
                ),
                description=(
                    'Check that explicit compatibility mapping tables do not duplicate or '
                    'conflict with docs/_meta/redirects.toml.'
                ),
            ),
            _usage_report_kwargs(
                'Doc redirect mapping duplication',
                'python -m scripts.checks.check_doc_redirect_mapping_duplication '
                '[--changed-only] [--base REF] [--head REF] [--redirects PATH] [PATH ...]',
                'Check that explicit compatibility mapping tables do not duplicate or conflict '
                'with docs/_meta/redirects.toml.',
            ),
        )
    ]


def test_ini_syntax_emits_usage_report_on_help(monkeypatch):
    reports = []

    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    _paths, exit_code = check_ini_syntax._parse_args(['--help'])  # noqa: SLF001

    assert exit_code == 0
    assert reports == [
        (
            reporting_module.render_check_usage(
                'INI syntax',
                usage='python -m scripts.checks.check_ini_syntax [PATH ...]',
                description='Validate INI/CFG syntax for repo files or provided paths.',
            ),
            _usage_report_kwargs(
                'INI syntax',
                'python -m scripts.checks.check_ini_syntax [PATH ...]',
                'Validate INI/CFG syntax for repo files or provided paths.',
            ),
        )
    ]


def test_non_semantic_naming_emits_usage_report_on_help(monkeypatch):
    reports = []

    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    _args, exit_code = check_non_semantic_naming._parse_args(['--help'])  # noqa: SLF001

    assert exit_code == 0
    assert reports == [
        (
            reporting_module.render_check_usage(
                'Semantic naming',
                usage=(
                    'python -m scripts.checks.check_non_semantic_naming '
                    '[--changed-only] [--base REF] [--head REF] [PATH ...]'
                ),
                description=(
                    'Check governed file names, OpenSpec change slugs, and semantic naming '
                    'exceptions.'
                ),
            ),
            _usage_report_kwargs(
                'Semantic naming',
                'python -m scripts.checks.check_non_semantic_naming '
                '[--changed-only] [--base REF] [--head REF] [PATH ...]',
                'Check governed file names, OpenSpec change slugs, and semantic naming exceptions.',
            ),
        )
    ]


def test_package_init_boundaries_emits_usage_report_on_help(monkeypatch):
    reports = []

    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    args, exit_code = check_package_init_boundaries._parse_args(['--help'])  # noqa: SLF001

    assert exit_code == 0
    assert args.help_requested is True
    assert reports == [
        (
            reporting_module.render_check_usage(
                'Package init boundary',
                usage=(
                    'python -m scripts.checks.check_package_init_boundaries '
                    '[--changed-only] [--base REF] [--head REF] [PATH ...]'
                ),
                description='Reject forwarding-style package __init__ surfaces in package sources.',
            ),
            _usage_report_kwargs(
                'Package init boundary',
                'python -m scripts.checks.check_package_init_boundaries '
                '[--changed-only] [--base REF] [--head REF] [PATH ...]',
                'Reject forwarding-style package __init__ surfaces in package sources.',
            ),
        )
    ]


def test_section_headers_emits_usage_report_on_help(monkeypatch):
    reports = []

    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    _fix, _paths, exit_code = check_section_headers._parse_args(['--help'])  # noqa: SLF001

    assert exit_code == 0
    assert reports == [
        (
            reporting_module.render_check_usage(
                'Section headers',
                usage='python -m scripts.checks.check_section_headers [--check|--fix] [PATH ...]',
                description='Root config section governance check (root-critical profile).',
            ),
            _usage_report_kwargs(
                'Section headers',
                'python -m scripts.checks.check_section_headers [--check|--fix] [PATH ...]',
                'Root config section governance check (root-critical profile).',
            ),
        )
    ]


def test_semantic_identifier_review_emits_usage_report_on_help(monkeypatch):
    reports = []

    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    _args, exit_code = check_semantic_identifier_review._parse_args(['--help'])  # noqa: SLF001

    assert exit_code == 0
    assert reports == [
        (
            reporting_module.render_check_usage(
                'Semantic identifier review',
                usage=(
                    'python -m scripts.checks.check_semantic_identifier_review '
                    '[--changed-only] [--base REF] [--head REF] [PATH ...]'
                ),
                description=(
                    'Require reviewed semantics for vague module buckets, structured-key '
                    'suffixes, and public identifier tokens.'
                ),
            ),
            _usage_report_kwargs(
                'Semantic identifier review',
                'python -m scripts.checks.check_semantic_identifier_review '
                '[--changed-only] [--base REF] [--head REF] [PATH ...]',
                'Require reviewed semantics for vague module buckets, structured-key suffixes, '
                'and public identifier tokens.',
            ),
        )
    ]

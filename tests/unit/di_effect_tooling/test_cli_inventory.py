"""Tests for cli.inventory — pure helper functions."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.cli.inventory as mod
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# _first_sentence
# ============================================================================


def test_first_sentence_basic():
    assert mod._first_sentence('Hello world. More text.') == 'Hello world.'  # noqa: SLF001


def test_first_sentence_empty():
    assert mod._first_sentence('') == ''  # noqa: SLF001


def test_first_sentence_no_period():
    assert mod._first_sentence('No period here') == 'No period here'  # noqa: SLF001


def test_first_sentence_decimal_number():
    result = mod._first_sentence('Version 3.12 is great. Next.')  # noqa: SLF001
    assert result == 'Version 3.12 is great.'


def test_first_sentence_exclamation():
    assert mod._first_sentence('Hello! World.') == 'Hello!'  # noqa: SLF001


def test_first_sentence_question():
    assert mod._first_sentence('Why? Because.') == 'Why?'  # noqa: SLF001


def test_first_sentence_quote_after_period():
    result = mod._first_sentence('Said "hello." Then left.')  # noqa: SLF001
    assert 'hello.' in result


# ============================================================================
# _is_sentence_boundary
# ============================================================================


def test_is_sentence_boundary_end_of_text():
    assert mod._is_sentence_boundary('end.', 3, 4) is True  # noqa: SLF001


def test_is_sentence_boundary_space_after():
    assert mod._is_sentence_boundary('A. B', 1, 4) is True  # noqa: SLF001


def test_is_sentence_boundary_no_space():
    assert mod._is_sentence_boundary('A.B', 1, 3) is False  # noqa: SLF001


def test_is_sentence_boundary_closing_quote():
    assert mod._is_sentence_boundary('A." B', 1, 5) is True  # noqa: SLF001


# ============================================================================
# _read_module_docstring
# ============================================================================


def test_read_module_docstring(tmp_path):
    script = tmp_path / 'test_script.py'
    script.write_text('"""This is a docstring."""\n\nprint("hello")\n', encoding='utf-8')
    result = mod._read_module_docstring(script)  # noqa: SLF001
    assert 'This is a docstring.' in result


def test_read_module_docstring_no_docstring(tmp_path):
    script = tmp_path / 'no_doc.py'
    script.write_text('# no docstring\nprint("hi")\n', encoding='utf-8')
    result = mod._read_module_docstring(script)  # noqa: SLF001
    assert result == ''


def test_read_module_docstring_nonexistent(tmp_path):
    result = mod._read_module_docstring(tmp_path / 'nope.py')  # noqa: SLF001
    assert result == ''


# ============================================================================
# _stat_token
# ============================================================================


def test_stat_token_existing(tmp_path):
    f = tmp_path / 'test.py'
    f.write_text('x = 1', encoding='utf-8')
    token = mod._stat_token(f)  # noqa: SLF001
    assert isinstance(token, str)
    assert len(token) > 0


def test_stat_token_missing(tmp_path):
    token = mod._stat_token(tmp_path / 'nope.py')  # noqa: SLF001
    assert token == '' or token is None


# ============================================================================
# _resolve_jobs
# ============================================================================


def test_resolve_jobs_small():
    result = mod._resolve_jobs(3)  # noqa: SLF001
    assert result >= 1


def test_resolve_jobs_large():
    result = mod._resolve_jobs(1000)  # noqa: SLF001
    assert result >= 1


# ============================================================================
# CliEntry
# ============================================================================


def test_cli_entry_init():
    entry = mod.CliEntry(
        command='python -m my.module', purpose='Do stuff.', source='scripts/run/my_module.py'
    )
    assert entry.command == 'python -m my.module'
    assert entry.purpose == 'Do stuff.'
    assert entry.source == 'scripts/run/my_module.py'


# ============================================================================
# is_cli_script
# ============================================================================


def test_is_cli_script_true(tmp_path):
    script = tmp_path / 'cli.py'
    script.write_text(
        '"""CLI."""\nimport typer\napp = typer.Typer()\n',
        encoding='utf-8',
    )
    assert mod.is_cli_script(script) is True


def test_is_cli_script_false(tmp_path):
    script = tmp_path / 'lib.py'
    script.write_text('"""Library."""\ndef foo(): pass\n', encoding='utf-8')
    assert mod.is_cli_script(script) is False


# ============================================================================
# _prune_cli_docstring_cache
# ============================================================================


def test_prune_cli_docstring_cache():
    entries = {'a': {'doc': 'A'}, 'b': {'doc': 'B'}, 'c': {'doc': 'C'}}
    removed = mod._prune_cli_docstring_cache(entries, keep_keys={'a', 'c'})  # noqa: SLF001
    assert removed is True
    assert 'b' not in entries
    assert 'a' in entries


def test_prune_cli_docstring_cache_nothing_to_remove():
    entries = {'a': {'doc': 'A'}}
    removed = mod._prune_cli_docstring_cache(entries, keep_keys={'a'})  # noqa: SLF001
    assert removed is False


# ============================================================================
# _prune_cli_script_cache
# ============================================================================


def test_prune_cli_script_cache():
    entries = {'x': {}, 'y': {}, 'z': {}}
    removed = mod._prune_cli_script_cache(entries, keep_keys={'x'})  # noqa: SLF001
    assert removed is True
    assert set(entries.keys()) == {'x'}


# ============================================================================
# _docstring_cache_get / _docstring_cache_set
# ============================================================================


def test_docstring_cache_roundtrip(tmp_path):
    script = tmp_path / 'test.py'
    script.write_text('x', encoding='utf-8')
    cache_ctx = {
        'root': tmp_path,
        'entries': {},
        'keys': set(),
        'state': {'dirty': False},
        'path': tmp_path / 'cache.json',
    }
    assert mod._docstring_cache_get(script, cache_ctx) is None  # noqa: SLF001
    mod._docstring_cache_set(script, 'My docstring.', cache_ctx)  # noqa: SLF001
    assert cache_ctx['state']['dirty'] is True


def test_docstring_cache_get_none_ctx(tmp_path):
    assert mod._docstring_cache_get(tmp_path / 'x.py', None) is None  # noqa: SLF001


# ============================================================================
# _resolve_cli_docstring_cache_enabled / _resolve_cli_script_cache_enabled
# ============================================================================


def test_resolve_cli_docstring_cache_enabled():
    result = mod._resolve_cli_docstring_cache_enabled()  # noqa: SLF001
    assert isinstance(result, bool)


def test_resolve_cli_script_cache_enabled():
    result = mod._resolve_cli_script_cache_enabled()  # noqa: SLF001
    assert isinstance(result, bool)


def test_resolve_doctor_entry_path_prefers_package_main(tmp_path):
    doctor_main = (
        tmp_path / 'packages' / 'di-effect-cli' / 'src' / 'di_effect_cli' / 'doctor' / '__main__.py'
    )
    doctor_main.parent.mkdir(parents=True, exist_ok=True)
    doctor_main.write_text('"""Doctor entrypoint."""\n', encoding='utf-8')

    assert mod.resolve_doctor_entry_path(tmp_path) == doctor_main


# ============================================================================
# build_cli_inventory (integration)
# ============================================================================


def test_build_cli_inventory():
    root = repo_root()
    entries = mod.build_cli_inventory(root)
    assert isinstance(entries, list)
    assert len(entries) > 0
    assert all(isinstance(e, mod.CliEntry) for e in entries)


# ============================================================================
# collect_cli_docstring_fingerprints (integration)
# ============================================================================


def test_collect_cli_docstring_fingerprints():
    root = repo_root()
    fingerprints = mod.collect_cli_docstring_fingerprints(root)
    assert fingerprints is None or isinstance(fingerprints, dict)

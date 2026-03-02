"""Sync PyCharm IDE settings from SSOT (template in config/ide/pycharm)."""

# ============================================================================
# Imports
# ============================================================================

import io
import os
import xml.etree.ElementTree as ET
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.packaging.pyproject_io import load_pyproject
from di_effect_tooling.python.policy import get_python_default
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


_DEFAULTS = SimpleNamespace(
    check=False,
    ide_dir='.config/ide/pycharm',
    sdk_name=None,
    ruff_mode='global',
    ruff_path=None,
    mypy_path=None,
    run_on_save=False,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Sync PyCharm IDE settings from SSOT.', add_completion=False)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    check: bool = typer.Option(
        _DEFAULTS.check,
        '--check',
        help='Check without writing changes.',
    ),
    ide_dir: str = typer.Option(
        _DEFAULTS.ide_dir,
        '--ide-dir',
        help='IDE settings directory.',
    ),
    sdk_name: Optional[str] = typer.Option(
        _DEFAULTS.sdk_name,
        '--sdk-name',
        help='PyCharm SDK name override.',
    ),
    ruff_mode: str = typer.Option(
        _DEFAULTS.ruff_mode,
        '--ruff-mode',
        help='Ruff mode override.',
    ),
    ruff_path: Optional[str] = typer.Option(
        _DEFAULTS.ruff_path,
        '--ruff-path',
        help='Ruff binary path override.',
    ),
    mypy_path: Optional[str] = typer.Option(
        _DEFAULTS.mypy_path,
        '--mypy-path',
        help='Mypy binary path override.',
    ),
    run_on_save: bool = typer.Option(
        _DEFAULTS.run_on_save,
        '--run-on-save/--no-run-on-save',
        help='Toggle run-on-save for IDE tools.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = SimpleNamespace(
        check=check,
        ide_dir=ide_dir,
        sdk_name=sdk_name,
        ruff_mode=ruff_mode,
        ruff_path=ruff_path,
        mypy_path=mypy_path,
        run_on_save=run_on_save,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _resolve_line_length(data: dict) -> int:
    """Resolve line length."""
    tool = data.get('tool')
    if not isinstance(tool, dict):
        return 100
    ruff = tool.get('ruff')
    if not isinstance(ruff, dict):
        return 100
    line_length = ruff.get('line-length')
    if isinstance(line_length, int):
        return line_length
    return 100


def _indent(elem: ET.Element, level: int = 0) -> None:
    """Return indent."""
    indent_text = '\n' + '  ' * level
    if len(elem):
        if not elem.text or not elem.text.strip():
            elem.text = indent_text + '  '
        for child in elem:
            _indent(child, level + 1)
        if not elem.tail or not elem.tail.strip():
            elem.tail = indent_text
    elif level and (not elem.tail or not elem.tail.strip()):
        elem.tail = indent_text


def _serialize(tree: ET.ElementTree) -> str:
    """Serialize."""
    root = tree.getroot()
    _indent(root)
    buffer = io.BytesIO()
    tree.write(buffer, encoding='UTF-8', xml_declaration=True)
    text = buffer.getvalue().decode('utf-8')
    if not text.endswith('\n'):
        text += '\n'
    return text


def _find_component(root: ET.Element, name: str, create: bool = False) -> Optional[ET.Element]:
    """Find component."""
    for component in root.findall('component'):
        if component.get('name') == name:
            return component
    if not create:
        return None
    component = ET.SubElement(root, 'component')
    component.set('name', name)
    return component


def _set_option(component: ET.Element, name: str, value: str) -> None:
    """Return set option."""
    for option in component.findall('option'):
        if option.get('name') == name:
            option.set('value', value)
            return
    option = ET.SubElement(component, 'option')
    option.set('name', name)
    option.set('value', value)


def _remove_option(component: ET.Element, name: str) -> None:
    """Return remove option."""
    for option in list(component.findall('option')):
        if option.get('name') == name:
            component.remove(option)


def _sync_misc(path: Path, sdk_name: Optional[str]) -> str:
    """Return sync misc."""
    tree = ET.parse(path)
    root = tree.getroot()
    for component in list(root.findall('component')):
        if component.get('name') == 'Black':
            root.remove(component)
    project_root = _find_component(root, 'ProjectRootManager', create=True)
    if project_root is not None and sdk_name:
        project_root.set('project-jdk-name', sdk_name)
        project_root.set('project-jdk-type', 'Python SDK')
    return _serialize(tree)


def _sync_iml(path: Path, sdk_name: Optional[str]) -> str:
    """Return sync iml."""
    tree = ET.parse(path)
    root = tree.getroot()
    if sdk_name:
        for entry in root.findall('.//orderEntry'):
            if entry.get('type') == 'jdk':
                entry.set('jdkName', sdk_name)
                entry.set('jdkType', 'Python SDK')
    return _serialize(tree)


def _sync_ruff(
    path: Path,
    ruff_mode: str,
    ruff_path: Optional[str],
    run_on_save: bool,
) -> str:
    """Return sync ruff."""
    tree = ET.parse(path)
    root = tree.getroot()
    component = _find_component(root, 'RuffConfigService', create=True)
    if component is None:
        return _serialize(tree)
    use_global = ruff_mode.lower() == 'global'
    _set_option(component, 'alwaysUseGlobalRuff', 'true' if use_global else 'false')
    if use_global:
        _set_option(component, 'globalRuffExecutablePath', ruff_path or 'ruff')
    else:
        _remove_option(component, 'globalRuffExecutablePath')
    _set_option(component, 'runRuffOnSave', 'true' if run_on_save else 'false')
    _set_option(component, 'runRuffOnReformatCode', 'true')
    _set_option(component, 'useRuffFormat', 'true')
    _set_option(component, 'useRuffLsp', 'false')
    _set_option(component, 'useRuffServer', 'false')
    _set_option(component, 'useRuffImportOptimizer', 'true')
    return _serialize(tree)


def _sync_mypy(path: Path, mypy_path: Optional[str]) -> str:
    """Return sync mypy."""
    tree = ET.parse(path)
    root = tree.getroot()
    component = _find_component(root, 'MypySettings', create=True)
    if component is None:
        return _serialize(tree)
    _set_option(component, 'projectDirectory', '$PROJECT_DIR$')
    _set_option(component, 'configFilePath', '$PROJECT_DIR$/pyproject.toml')
    _set_option(component, 'arguments', '')
    _set_option(component, 'excludeNonProjectFiles', 'true')
    if mypy_path:
        _set_option(component, 'useProjectSdk', 'false')
        _set_option(component, 'executablePath', mypy_path)
    else:
        _set_option(component, 'useProjectSdk', 'true')
        _remove_option(component, 'executablePath')
    return _serialize(tree)


def _sync_code_style_config(path: Path) -> str:
    """Return sync code style config."""
    tree = ET.parse(path)
    root = tree.getroot()
    state = root.find('state')
    if state is None:
        state = ET.SubElement(root, 'state')
    _set_option(state, 'USE_PER_PROJECT_SETTINGS', 'true')
    _set_option(state, 'PREFERRED_PROJECT_CODE_STYLE', 'Project')
    return _serialize(tree)


def _sync_code_style_project(path: Path, line_length: int) -> str:
    """Return sync code style project."""
    tree = ET.parse(path)
    root = tree.getroot()
    settings = root.find('.//codeStyleSettings[@language="Python"]')
    if settings is None:
        return _serialize(tree)
    for option in settings.findall('option'):
        if option.get('name') == 'RIGHT_MARGIN':
            option.set('value', str(line_length))
            break
    else:
        option = ET.SubElement(settings, 'option')
        option.set('name', 'RIGHT_MARGIN')
        option.set('value', str(line_length))
    return _serialize(tree)


def _sync_profiles_settings(path: Path) -> str:
    """Return sync profiles settings."""
    tree = ET.parse(path)
    root = tree.getroot()
    settings = root.find('settings')
    if settings is None:
        settings = ET.SubElement(root, 'settings')
    _set_option(settings, 'PROJECT_PROFILE', 'Project Default')
    _set_option(settings, 'USE_PROJECT_PROFILE', 'true')
    version = settings.find('version')
    if version is None:
        version = ET.SubElement(settings, 'version')
    version.set('value', '1.0')
    return _serialize(tree)


def _sync_inspection_profile(path: Path) -> str:
    """Return sync inspection profile."""
    tree = ET.parse(path)
    root = tree.getroot()
    profile = root.find('profile')
    if profile is None:
        return _serialize(tree)
    found = {'MypyInspection': False, 'RuffInspection': False}
    for tool in profile.findall('inspection_tool'):
        class_name = tool.get('class') or ''
        if class_name in found:
            tool.set('enabled', 'true')
            tool.set('enabled_by_default', 'true')
            tool.set('level', 'ERROR' if class_name == 'MypyInspection' else 'WARNING')
            found[class_name] = True
            continue
        tool.set('enabled', 'false')
        tool.set('enabled_by_default', 'false')
    for class_name, present in found.items():
        if present:
            continue
        tool = ET.SubElement(profile, 'inspection_tool')
        tool.set('class', class_name)
        tool.set('enabled', 'true')
        tool.set('enabled_by_default', 'true')
        tool.set('level', 'ERROR' if class_name == 'MypyInspection' else 'WARNING')
    return _serialize(tree)


def _sync_file(
    path: Path,
    updated: str,
    check: bool,
    changed: list,
    missing: list,
) -> None:
    """Return sync file."""
    if not path.exists():
        missing.append(str(path))
        return
    original = read_text(path, encoding='utf-8')
    if original == updated:
        return
    changed.append(str(path))
    if not check:
        write_text(path, updated, encoding='utf-8', newline='\n')


def _run(args: SimpleNamespace) -> int:
    """Run."""
    root = repo_root()
    idea_dir = (root / args.ide_dir).resolve()
    if not idea_dir.exists():
        emit_line('IDE settings directory not found: {0}'.format(idea_dir))
        return 2

    pyproject = root / 'pyproject.toml'
    data = load_pyproject(pyproject)
    line_length = _resolve_line_length(data)
    python_default = get_python_default(root)
    sdk_name = (
        args.sdk_name
        or os.environ.get('DI_EFFECT_IDE_SDK_NAME')
        or f'Python {python_default} (di-effect)'
    )
    ruff_path = args.ruff_path or os.environ.get('DI_EFFECT_IDE_RUFF_PATH')
    mypy_path = args.mypy_path or os.environ.get('DI_EFFECT_IDE_MYPY_PATH')

    changed: list = []
    missing: list = []

    _sync_file(
        idea_dir / 'misc.xml',
        _sync_misc(idea_dir / 'misc.xml', sdk_name),
        args.check,
        changed,
        missing,
    )
    _sync_file(
        idea_dir / 'project.iml',
        _sync_iml(idea_dir / 'project.iml', sdk_name),
        args.check,
        changed,
        missing,
    )
    _sync_file(
        idea_dir / 'ruff.xml',
        _sync_ruff(idea_dir / 'ruff.xml', args.ruff_mode, ruff_path, args.run_on_save),
        args.check,
        changed,
        missing,
    )
    _sync_file(
        idea_dir / 'MypyPlugin.xml',
        _sync_mypy(idea_dir / 'MypyPlugin.xml', mypy_path),
        args.check,
        changed,
        missing,
    )
    _sync_file(
        idea_dir / 'codeStyles' / 'codeStyleConfig.xml',
        _sync_code_style_config(idea_dir / 'codeStyles' / 'codeStyleConfig.xml'),
        args.check,
        changed,
        missing,
    )
    _sync_file(
        idea_dir / 'codeStyles' / 'Project.xml',
        _sync_code_style_project(idea_dir / 'codeStyles' / 'Project.xml', line_length),
        args.check,
        changed,
        missing,
    )
    _sync_file(
        idea_dir / 'inspectionProfiles' / 'profiles_settings.xml',
        _sync_profiles_settings(idea_dir / 'inspectionProfiles' / 'profiles_settings.xml'),
        args.check,
        changed,
        missing,
    )
    _sync_file(
        idea_dir / 'inspectionProfiles' / 'Project_Default.xml',
        _sync_inspection_profile(idea_dir / 'inspectionProfiles' / 'Project_Default.xml'),
        args.check,
        changed,
        missing,
    )

    if missing:
        emit_line('Missing IDE files:')
        for item in missing:
            emit_line(f'- {item}')
        return 2

    if not changed:
        emit_line('IDE settings already aligned.')
        return 0

    if args.check:
        emit_line('IDE settings are out of date. Run scripts/sync/sync_ide_settings.py')
        return 1

    emit_line('Updated IDE settings:')
    for item in changed:
        emit_line(f'- {item}')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

"""Sync PyCharm IDE settings from SSOT (template in config/ide/pycharm)."""

# ============================================================================
# Imports
# ============================================================================

from contextlib import contextmanager
import io
import json
import os
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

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
from di_effect_tooling.repo.packages import iter_package_dirs
from di_effect_tooling.repo.packages import package_src_paths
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

_ROOT_SOURCE_DIRS = ('scripts', 'examples', 'tools')
_ROOT_TEST_SOURCE_DIRS = ('tests',)
_ROOT_EXCLUDE_DIRS = (
    '.build',
    '.mypy_cache',
    '.pytest_cache',
    '.ruff_cache',
    '.tox',
    '.venv',
    'build',
    'dist',
    'docs/_build',
    'var',
    'venv',
)
_JUNIE_CONTROLLED_KEYS = ('guidelinesPath',)
_SYNC_LOCK_RELATIVE = Path('var/tmp/ide-settings-sync.lock')
_SYNC_LOCK_TIMEOUT_SECONDS = 30.0
_SYNC_LOCK_POLL_SECONDS = 0.2
_SYNC_LOCK_STALE_SECONDS = 300.0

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


def _sync_lock_message(lock_path: Path) -> str:
    """Return the lock contention message."""
    return (
        'IDE settings sync is already running; wait for the active sync/check to finish. '
        'If no sync is active, remove stale lock {0}.'.format(lock_path)
    )


def _remove_stale_sync_lock(lock_path: Path) -> bool:
    """Remove a stale sync lock file when it is older than the safety window."""
    try:
        mtime = lock_path.stat().st_mtime
    except OSError:
        return False
    if time.time() - mtime < _SYNC_LOCK_STALE_SECONDS:
        return False
    try:
        lock_path.unlink()
    except FileNotFoundError:
        return True
    except OSError:
        return False
    emit_line(f'Removed stale IDE settings sync lock: {lock_path}')
    return True


@contextmanager
def _ide_sync_lock(root: Path):
    """Serialize IDE sync/apply/check calls within one repo."""
    lock_path = root / _SYNC_LOCK_RELATIVE
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.time() + _SYNC_LOCK_TIMEOUT_SECONDS
    waiting = False
    while True:
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            if _remove_stale_sync_lock(lock_path):
                continue
            if time.time() >= deadline:
                raise RuntimeError(_sync_lock_message(lock_path))
            if not waiting:
                emit_line('IDE settings sync lock busy; waiting for active sync/check to finish...')
                waiting = True
            time.sleep(_SYNC_LOCK_POLL_SECONDS)
            continue
        try:
            payload = 'pid={0}\nstarted_at={1}\n'.format(os.getpid(), int(time.time()))
            os.write(fd, payload.encode('utf-8'))
        except Exception:
            try:
                os.close(fd)
            finally:
                try:
                    lock_path.unlink()
                except OSError:
                    pass
            raise
        else:
            os.close(fd)
        break
    try:
        yield
    finally:
        try:
            lock_path.unlink()
        except FileNotFoundError:
            pass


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


def _parse_xml(path: Path, template_path: Optional[Path] = None) -> ET.ElementTree:
    """Parse XML, preferring the tracked template when available."""
    source_path = template_path if template_path is not None and template_path.exists() else path
    return ET.parse(source_path)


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


def _project_tree() -> ET.ElementTree:
    """Return a new IntelliJ project XML tree."""
    root = ET.Element('project')
    root.set('version', '4')
    return ET.ElementTree(root)


def _repo_relative(path: Path, root: Path) -> str:
    """Return one repo-relative POSIX path."""
    return path.relative_to(root).as_posix()


def _module_url(relative_path: str) -> str:
    """Return one module-relative file URL."""
    normalized = str(relative_path or '').strip().replace('\\', '/').strip('/')
    if not normalized:
        return 'file://$MODULE_DIR$'
    return 'file://$MODULE_DIR$/{0}'.format(normalized)


def _project_relative_url(relative_path: str) -> str:
    """Return one project-relative file URL."""
    normalized = str(relative_path or '').strip().replace('\\', '/')
    while normalized.startswith('./'):
        normalized = normalized[2:]
    normalized = normalized.strip('/')
    if not normalized:
        return 'file://$PROJECT_DIR$'
    return 'file://$PROJECT_DIR$/{0}'.format(normalized)


def _project_relative_path(relative_path: str) -> str:
    """Return one project-relative path token."""
    normalized = str(relative_path or '').strip().replace('\\', '/')
    while normalized.startswith('./'):
        normalized = normalized[2:]
    return normalized.strip('/')


def _append_unique(entries: List[Tuple[str, bool]], relative_path: str, is_test: bool) -> None:
    """Append one source folder spec when it is not already present."""
    candidate = (relative_path, is_test)
    if candidate not in entries:
        entries.append(candidate)


def _append_unique_path(entries: List[str], relative_path: str) -> None:
    """Append one path when it is not already present."""
    if relative_path not in entries:
        entries.append(relative_path)


def _source_folder_specs(root: Path) -> List[Tuple[str, bool]]:
    """Return canonical source folder specs for the repo."""
    specs: List[Tuple[str, bool]] = []
    for path in package_src_paths(root):
        _append_unique(specs, _repo_relative(path, root), False)
    for relative_path in _ROOT_SOURCE_DIRS:
        _append_unique(specs, relative_path, False)
    for relative_path in _ROOT_TEST_SOURCE_DIRS:
        _append_unique(specs, relative_path, True)
    return specs


def _exclude_folder_specs(root: Path) -> List[str]:
    """Return canonical exclude folder specs for the repo."""
    specs: List[str] = []
    for relative_path in _ROOT_EXCLUDE_DIRS:
        _append_unique_path(specs, Path(relative_path).as_posix())
    for package_dir in iter_package_dirs(root):
        _append_unique_path(specs, _repo_relative(package_dir / 'dist', root))
    return specs


def _sync_iml_content(root: ET.Element, repo_path: Path) -> None:
    """Rewrite source and exclude roots for the project module."""
    component = root.find(".//component[@name='NewModuleRootManager']")
    if component is None:
        return
    content = component.find('content')
    if content is None:
        content = ET.SubElement(component, 'content')
    content.set('url', _module_url(''))
    for child in list(content):
        if child.tag in ('sourceFolder', 'excludeFolder'):
            content.remove(child)
    for relative_path, is_test in _source_folder_specs(repo_path):
        source_folder = ET.SubElement(content, 'sourceFolder')
        source_folder.set('url', _module_url(relative_path))
        source_folder.set('isTestSource', 'true' if is_test else 'false')
    for relative_path in _exclude_folder_specs(repo_path):
        exclude_folder = ET.SubElement(content, 'excludeFolder')
        exclude_folder.set('url', _module_url(relative_path))


def _resolve_iml_path(idea_dir: Path) -> Path:
    """Return the module file path for one IDE directory.

    Local PyCharm projects commonly store the module under a project-specific
    filename like ``di-effect.iml`` while the tracked template uses
    ``project.iml``. Prefer the template name when present, then fall back to
    ``modules.xml`` or the single ``*.iml`` file in the directory.
    """
    default = idea_dir / 'project.iml'
    if default.exists():
        return default

    modules_path = idea_dir / 'modules.xml'
    if modules_path.exists():
        try:
            tree = ET.parse(modules_path)
        except ET.ParseError:
            tree = None
        if tree is not None:
            root = tree.getroot()
            for module in root.findall('.//module'):
                for attribute in ('filepath', 'fileurl'):
                    raw_value = str(module.get(attribute, '') or '').strip()
                    if not raw_value:
                        continue
                    normalized = raw_value.replace('file://', '')
                    candidate_name = Path(normalized).name
                    if candidate_name:
                        return idea_dir / candidate_name

    matches = sorted(idea_dir.glob('*.iml'))
    if len(matches) == 1:
        return matches[0]
    return default


def _sync_iml(
    path: Path,
    sdk_name: Optional[str],
    *,
    repo_path: Optional[Path] = None,
    template_path: Optional[Path] = None,
) -> str:
    """Return sync iml."""
    source_path = template_path if template_path is not None and template_path.exists() else path
    tree = ET.parse(source_path)
    root = tree.getroot()
    _sync_iml_content(root, repo_path or repo_root())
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
    *,
    template_path: Optional[Path] = None,
) -> str:
    """Return sync ruff."""
    tree = _parse_xml(path, template_path)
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


def _sync_mypy(
    path: Path, mypy_path: Optional[str], *, template_path: Optional[Path] = None
) -> str:
    """Return sync mypy."""
    tree = _parse_xml(path, template_path)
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


def _sync_code_style_config(path: Path, *, template_path: Optional[Path] = None) -> str:
    """Return sync code style config."""
    tree = _parse_xml(path, template_path)
    root = tree.getroot()
    state = root.find('state')
    if state is None:
        state = ET.SubElement(root, 'state')
    _set_option(state, 'USE_PER_PROJECT_SETTINGS', 'true')
    _set_option(state, 'PREFERRED_PROJECT_CODE_STYLE', 'Project')
    return _serialize(tree)


def _sync_code_style_project(
    path: Path, line_length: int, *, template_path: Optional[Path] = None
) -> str:
    """Return sync code style project."""
    tree = _parse_xml(path, template_path)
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


def _sync_profiles_settings(path: Path, *, template_path: Optional[Path] = None) -> str:
    """Return sync profiles settings."""
    tree = _parse_xml(path, template_path)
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


def _sync_inspection_profile(path: Path, *, template_path: Optional[Path] = None) -> str:
    """Return sync inspection profile."""
    tree = _parse_xml(path, template_path)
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


def _load_junie_settings(path: Path) -> dict:
    """Load Junie project settings from one XML file."""
    if not path.exists():
        return {}
    try:
        tree = ET.parse(path)
    except ET.ParseError:
        return {}
    component = _find_component(tree.getroot(), 'JunieProject')
    if component is None:
        return {}
    raw = (component.text or '').strip()
    if not raw:
        return {}
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def _render_junie_settings(data: dict) -> str:
    """Render Junie project settings XML."""
    payload = json.dumps(data, indent=2, ensure_ascii=True)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<project version="4">\n'
        f'  <component name="JunieProject"><![CDATA[{payload}]]></component>\n'
        '</project>\n'
    )


def _sync_junie(path: Path, *, template_path: Optional[Path] = None) -> str:
    """Return sync Junie settings while preserving local interaction preferences."""
    template_settings = _load_junie_settings(template_path or path)
    current_settings = _load_junie_settings(path)
    updated = dict(current_settings)
    for key in _JUNIE_CONTROLLED_KEYS:
        if key in template_settings:
            updated[key] = template_settings[key]
        else:
            updated.pop(key, None)
    if not updated:
        for key in _JUNIE_CONTROLLED_KEYS:
            if key in template_settings:
                updated[key] = template_settings[key]
    return _render_junie_settings(updated)


def _sync_modules(module_project_path: str) -> str:
    """Return sync modules.xml content for one IDE directory."""
    tree = _project_tree()
    root = tree.getroot()
    component = ET.SubElement(root, 'component')
    component.set('name', 'ProjectModuleManager')
    modules = ET.SubElement(component, 'modules')
    module = ET.SubElement(modules, 'module')
    module.set('fileurl', _project_relative_url(module_project_path))
    module.set('filepath', '$PROJECT_DIR$/{0}'.format(_project_relative_path(module_project_path)))
    return _serialize(tree)


def _sync_vcs() -> str:
    """Return sync vcs.xml content for one IDE directory."""
    tree = _project_tree()
    root = tree.getroot()
    component = ET.SubElement(root, 'component')
    component.set('name', 'VcsDirectoryMappings')
    mapping = ET.SubElement(component, 'mapping')
    mapping.set('directory', '$PROJECT_DIR$')
    mapping.set('vcs', 'Git')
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


def _sync_generated_file(
    path: Path,
    updated: str,
    check: bool,
    changed: list,
) -> None:
    """Sync one generated file and create it when missing."""
    if path.exists():
        original = read_text(path, encoding='utf-8')
        if original == updated:
            return
    changed.append(str(path))
    if not check:
        path.parent.mkdir(parents=True, exist_ok=True)
        write_text(path, updated, encoding='utf-8', newline='\n')


def _sync_optional_inspection_profiles(
    template_dir: Path,
    target_dir: Path,
    check: bool,
    changed: list,
) -> None:
    """Sync additional shared inspection profiles shipped with the template."""
    if not template_dir.exists():
        return
    managed_names = {'profiles_settings.xml', 'Project_Default.xml'}
    for template_path in sorted(template_dir.glob('*.xml')):
        if template_path.name in managed_names:
            continue
        _sync_generated_file(
            target_dir / template_path.name,
            read_text(template_path, encoding='utf-8'),
            check,
            changed,
        )


def _sync_template_file(
    template_path: Path,
    target_path: Path,
    check: bool,
    changed: list,
) -> None:
    """Sync one managed text file directly from the tracked template."""
    if not template_path.exists():
        return
    _sync_generated_file(
        target_path,
        read_text(template_path, encoding='utf-8'),
        check,
        changed,
    )


def _sync_template_tree(
    template_dir: Path,
    target_dir: Path,
    check: bool,
    changed: list,
) -> None:
    """Sync managed text files from a template tree without deleting local extras."""
    if not template_dir.exists():
        return
    for template_path in sorted(template_dir.rglob('*')):
        if not template_path.is_file():
            continue
        relative_path = template_path.relative_to(template_dir)
        target_path = target_dir / relative_path
        updated = read_text(template_path, encoding='utf-8')
        if target_path.exists():
            original = read_text(target_path, encoding='utf-8')
            if original == updated:
                continue
        changed.append(str(target_path))
        if not check:
            target_path.parent.mkdir(parents=True, exist_ok=True)
            write_text(target_path, updated, encoding='utf-8', newline='\n')


def _sync_additional_top_level_template_files(
    template_root: Path,
    target_root: Path,
    *,
    managed_names: Set[str],
    check: bool,
    changed: List[str],
) -> None:
    """Sync extra tracked top-level template files not handled by dedicated logic."""
    if not template_root.exists():
        return
    for template_path in sorted(template_root.iterdir()):
        if not template_path.is_file():
            continue
        if template_path.name in managed_names:
            continue
        _sync_template_file(
            template_path,
            target_root / template_path.name,
            check,
            changed,
        )


def _emit_sync_result(*, check: bool, changed: List[str]) -> int:
    """Emit final sync status and return the matching exit code."""
    if not changed:
        emit_line('IDE settings already aligned.')
        return 0
    if check:
        emit_line('IDE settings are out of date:')
        for item in changed:
            emit_line(f'- {item}')
        emit_line('Run scripts/sync/sync_ide_settings.py or python -m scripts.run.run_ide_apply')
        return 1
    emit_line('Updated IDE settings:')
    for item in changed:
        emit_line(f'- {item}')
    return 0


def _run_locked(args: SimpleNamespace, root: Path, idea_dir: Path) -> int:
    """Run once the sync lock has been acquired."""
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
    template_root = root / '.config' / 'ide' / 'pycharm'
    iml_path = _resolve_iml_path(idea_dir)
    module_file_name = iml_path.name
    module_project_path = '{0}/{1}'.format(_project_relative_path(args.ide_dir), module_file_name)
    iml_template_path = template_root / 'project.iml'
    ruff_template_path = template_root / 'ruff.xml'
    mypy_template_path = template_root / 'MypyPlugin.xml'
    code_style_config_template_path = template_root / 'codeStyles' / 'codeStyleConfig.xml'
    code_style_project_template_path = template_root / 'codeStyles' / 'Project.xml'
    profiles_settings_template_path = template_root / 'inspectionProfiles' / 'profiles_settings.xml'
    inspection_profile_template_path = template_root / 'inspectionProfiles' / 'Project_Default.xml'
    junie_template_path = template_root / 'junie.xml'

    _sync_generated_file(
        idea_dir / 'modules.xml',
        _sync_modules(module_project_path),
        args.check,
        changed,
    )
    _sync_generated_file(
        idea_dir / 'vcs.xml',
        _sync_vcs(),
        args.check,
        changed,
    )
    _sync_file(
        idea_dir / 'misc.xml',
        _sync_misc(idea_dir / 'misc.xml', sdk_name),
        args.check,
        changed,
        missing,
    )
    _sync_file(
        iml_path,
        _sync_iml(iml_path, sdk_name, repo_path=root, template_path=iml_template_path),
        args.check,
        changed,
        missing,
    )
    _sync_file(
        idea_dir / 'ruff.xml',
        _sync_ruff(
            idea_dir / 'ruff.xml',
            args.ruff_mode,
            ruff_path,
            args.run_on_save,
            template_path=ruff_template_path,
        ),
        args.check,
        changed,
        missing,
    )
    _sync_file(
        idea_dir / 'MypyPlugin.xml',
        _sync_mypy(
            idea_dir / 'MypyPlugin.xml',
            mypy_path,
            template_path=mypy_template_path,
        ),
        args.check,
        changed,
        missing,
    )
    _sync_file(
        idea_dir / 'codeStyles' / 'codeStyleConfig.xml',
        _sync_code_style_config(
            idea_dir / 'codeStyles' / 'codeStyleConfig.xml',
            template_path=code_style_config_template_path,
        ),
        args.check,
        changed,
        missing,
    )
    _sync_file(
        idea_dir / 'codeStyles' / 'Project.xml',
        _sync_code_style_project(
            idea_dir / 'codeStyles' / 'Project.xml',
            line_length,
            template_path=code_style_project_template_path,
        ),
        args.check,
        changed,
        missing,
    )
    _sync_file(
        idea_dir / 'inspectionProfiles' / 'profiles_settings.xml',
        _sync_profiles_settings(
            idea_dir / 'inspectionProfiles' / 'profiles_settings.xml',
            template_path=profiles_settings_template_path,
        ),
        args.check,
        changed,
        missing,
    )
    _sync_file(
        idea_dir / 'inspectionProfiles' / 'Project_Default.xml',
        _sync_inspection_profile(
            idea_dir / 'inspectionProfiles' / 'Project_Default.xml',
            template_path=inspection_profile_template_path,
        ),
        args.check,
        changed,
        missing,
    )
    _sync_optional_inspection_profiles(
        template_root / 'inspectionProfiles',
        idea_dir / 'inspectionProfiles',
        args.check,
        changed,
    )
    _sync_generated_file(
        idea_dir / 'junie.xml',
        _sync_junie(idea_dir / 'junie.xml', template_path=junie_template_path),
        args.check,
        changed,
    )
    _sync_additional_top_level_template_files(
        template_root,
        idea_dir,
        managed_names={
            'MypyPlugin.xml',
            'misc.xml',
            'modules.xml',
            'project.iml',
            'ruff.xml',
            'vcs.xml',
            'junie.xml',
        },
        check=args.check,
        changed=changed,
    )
    _sync_template_tree(
        template_root / 'runConfigurations',
        idea_dir / 'runConfigurations',
        args.check,
        changed,
    )

    if missing:
        emit_line('Missing IDE files:')
        for item in missing:
            emit_line(f'- {item}')
        return 2

    return _emit_sync_result(check=bool(args.check), changed=changed)


def _run(args: SimpleNamespace) -> int:
    """Run."""
    root = repo_root()
    idea_dir = (root / args.ide_dir).resolve()
    if not idea_dir.exists():
        emit_line('IDE settings directory not found: {0}'.format(idea_dir))
        return 2
    try:
        with _ide_sync_lock(root):
            return _run_locked(args, root, idea_dir)
    except RuntimeError as exc:
        emit_line(str(exc))
        return 2


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

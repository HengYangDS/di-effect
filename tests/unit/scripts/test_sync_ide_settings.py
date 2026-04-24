"""Tests for scripts.sync.sync_ide_settings."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from typing import List

from scripts.sync import sync_ide_settings as sync

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


def _create_repo_layout(root: Path) -> None:
    for relative_path in (
        '.config/ide/pycharm/runConfigurations',
        'packages/di-effect-stdlib/src/di_effect_stdlib',
        'packages/di-effect-tooling/src/di_effect_tooling',
        'scripts',
        'examples',
        'tools',
        'tests',
    ):
        (root / relative_path).mkdir(parents=True, exist_ok=True)


# ============================================================================
# Tests
# ============================================================================


def test_resolve_iml_path_uses_modules_xml_entry(tmp_path: Path):
    idea_dir = tmp_path / '.idea'
    idea_dir.mkdir()
    _write(
        idea_dir / 'modules.xml',
        """<?xml version="1.0" encoding="UTF-8"?>
<project version="4">
  <component name="ProjectModuleManager">
    <modules>
      <module
        fileurl="file://$PROJECT_DIR$/.idea/di-effect.iml"
        filepath="$PROJECT_DIR$/.idea/di-effect.iml"
      />
    </modules>
  </component>
</project>
""",
    )

    resolved = sync._resolve_iml_path(idea_dir)  # noqa: SLF001

    assert resolved == idea_dir / 'di-effect.iml'


def test_sync_modules_uses_project_relative_module_path():
    updated = sync._sync_modules('.config/ide/pycharm/project.iml')  # noqa: SLF001

    assert '$PROJECT_DIR$/.config/ide/pycharm/project.iml' in updated
    assert 'file://$PROJECT_DIR$/.config/ide/pycharm/project.iml' in updated


def test_sync_junie_preserves_local_interaction_settings(tmp_path: Path):
    target = tmp_path / '.idea' / 'junie.xml'
    template = tmp_path / '.config' / 'ide' / 'pycharm' / 'junie.xml'
    _write(
        template,
        """<?xml version="1.0" encoding="UTF-8"?>
<project version="4">
  <component name="JunieProject"><![CDATA[{
  "guidelinesPath": "AGENTS.md"
}]]></component>
</project>
""",
    )
    _write(
        target,
        """<?xml version="1.0" encoding="UTF-8"?>
<project version="4">
  <component name="JunieProject"><![CDATA[{
  "questionFrequencyLevel": "AskWhenNeeded",
  "guidelinesPath": "rules\\\\guidelines.md",
  "mode": "Ask"
}]]></component>
</project>
""",
    )

    updated = sync._sync_junie(target, template_path=template)  # noqa: SLF001

    assert '"guidelinesPath": "AGENTS.md"' in updated
    assert 'rules\\\\guidelines.md' not in updated
    assert '"questionFrequencyLevel": "AskWhenNeeded"' in updated
    assert '"mode": "Ask"' in updated


def test_sync_iml_uses_template_source_roots_for_local_module(tmp_path: Path):
    _create_repo_layout(tmp_path)
    target = tmp_path / '.idea' / 'di-effect.iml'
    template = tmp_path / '.config' / 'ide' / 'pycharm' / 'project.iml'
    _write(
        target,
        """<?xml version="1.0" encoding="UTF-8"?>
<module type="PYTHON_MODULE" version="4">
  <component name="NewModuleRootManager">
    <content url="file://$MODULE_DIR$" />
    <orderEntry type="jdk" jdkName="Python 3.14" jdkType="Python SDK" />
    <orderEntry type="sourceFolder" forTests="false" />
  </component>
</module>
""",
    )
    _write(
        template,
        """<?xml version="1.0" encoding="UTF-8"?>
<module type="PYTHON_MODULE" version="4">
  <component name="NewModuleRootManager">
    <content url="file://$MODULE_DIR$">
      <sourceFolder url="file://$MODULE_DIR$/packages/di-effect-stdlib/src" isTestSource="false" />
    </content>
    <orderEntry type="jdk" jdkName="Python 3.12 (di-effect)" jdkType="Python SDK" />
    <orderEntry type="sourceFolder" forTests="false" />
  </component>
</module>
""",
    )

    updated = sync._sync_iml(  # noqa: SLF001
        target,
        'Python 3.12 (di-effect)',
        repo_path=tmp_path,
        template_path=template,
    )

    assert 'packages/di-effect-stdlib/src' in updated
    assert 'packages/di-effect-tooling/src' in updated
    assert 'file://$MODULE_DIR$/scripts' in updated
    assert 'file://$MODULE_DIR$/tests' in updated
    assert 'jdkName="Python 3.12 (di-effect)"' in updated
    assert 'Python 3.14' not in updated


def test_sync_ruff_prefers_template_source_for_local_file(tmp_path: Path):
    target = tmp_path / '.idea' / 'ruff.xml'
    template = tmp_path / '.config' / 'ide' / 'pycharm' / 'ruff.xml'
    _write(
        target,
        """<?xml version="1.0" encoding="UTF-8"?>
<project version="4">
  <component name="RuffConfigService">
    <option name="staleRuff" value="true" />
  </component>
</project>
""",
    )
    _write(
        template,
        """<?xml version="1.0" encoding="UTF-8"?>
<project version="4">
  <component name="RuffConfigService">
    <option name="useRuffServer" value="true" />
  </component>
</project>
""",
    )

    updated = sync._sync_ruff(  # noqa: SLF001
        target,
        'global',
        None,
        False,
        template_path=template,
    )

    assert 'staleRuff' not in updated
    assert 'alwaysUseGlobalRuff' in updated
    assert 'useRuffServer' in updated


def test_sync_inspection_profile_prefers_template_source_for_local_file(tmp_path: Path):
    target = tmp_path / '.idea' / 'inspectionProfiles' / 'Project_Default.xml'
    template = (
        tmp_path / '.config' / 'ide' / 'pycharm' / 'inspectionProfiles' / 'Project_Default.xml'
    )
    _write(
        target,
        """<?xml version="1.0" encoding="UTF-8"?>
<component name="InspectionProjectProfileManager">
  <profile version="1.0">
    <option name="myName" value="Local Drift" />
  </profile>
</component>
""",
    )
    _write(
        template,
        """<?xml version="1.0" encoding="UTF-8"?>
<component name="InspectionProjectProfileManager">
  <profile version="1.0" is_locked="true">
    <option name="myName" value="Project Default" />
    <inspection_tool class="SpellCheckingInspection" enabled="false" level="TYPO" enabled_by_default="false" />
  </profile>
</component>
""",
    )

    updated = sync._sync_inspection_profile(  # noqa: SLF001
        target,
        template_path=template,
    )

    assert 'Local Drift' not in updated
    assert 'Project Default' in updated
    assert 'SpellCheckingInspection' in updated
    assert 'RuffInspection' in updated
    assert 'MypyInspection' in updated


def test_sync_file_creates_missing_managed_file_on_apply(tmp_path: Path):
    target = tmp_path / '.idea' / 'ruff.xml'
    changed = []
    missing = []

    sync._sync_file(  # noqa: SLF001
        target,
        '<project version="4" />\n',
        False,
        changed,
        missing,
    )

    assert changed == [str(target)]
    assert missing == []
    assert target.read_text(encoding='utf-8') == '<project version="4" />\n'


def test_sync_file_reports_missing_managed_file_in_check_mode(tmp_path: Path):
    target = tmp_path / '.idea' / 'ruff.xml'
    changed = []
    missing = []

    sync._sync_file(  # noqa: SLF001
        target,
        '<project version="4" />\n',
        True,
        changed,
        missing,
    )

    assert changed == [str(target)]
    assert missing == [str(target)]
    assert not target.exists()


def test_run_updates_local_module_declared_in_modules_xml(monkeypatch, request):
    temp_dir = TemporaryDirectory(prefix='di-ide-')
    request.addfinalizer(temp_dir.cleanup)
    root = Path(temp_dir.name)
    _create_repo_layout(root)
    idea_dir = root / '.idea'
    template_dir = root / '.config' / 'ide' / 'pycharm'
    _write(
        idea_dir / 'modules.xml',
        """<?xml version="1.0" encoding="UTF-8"?>
<project version="4">
  <component name="ProjectModuleManager">
    <modules>
      <module
        fileurl="file://$PROJECT_DIR$/.idea/di-effect.iml"
        filepath="$PROJECT_DIR$/.idea/di-effect.iml"
      />
    </modules>
  </component>
</project>
""",
    )
    _write(
        idea_dir / 'misc.xml',
        """<?xml version="1.0" encoding="UTF-8"?>
<project version="4">
  <component name="ProjectRootManager" version="2" project-jdk-name="Python 3.14" project-jdk-type="Python SDK" />
</project>
""",
    )
    _write(
        idea_dir / 'di-effect.iml',
        """<?xml version="1.0" encoding="UTF-8"?>
<module type="PYTHON_MODULE" version="4">
  <component name="NewModuleRootManager">
    <content url="file://$MODULE_DIR$" />
    <orderEntry type="jdk" jdkName="Python 3.14" jdkType="Python SDK" />
    <orderEntry type="sourceFolder" forTests="false" />
  </component>
</module>
""",
    )
    _write(
        template_dir / 'project.iml',
        """<?xml version="1.0" encoding="UTF-8"?>
<module type="PYTHON_MODULE" version="4">
  <component name="NewModuleRootManager">
    <content url="file://$MODULE_DIR$">
      <sourceFolder url="file://$MODULE_DIR$/packages/di-effect-stdlib/src" isTestSource="false" />
    </content>
    <orderEntry type="jdk" jdkName="Python 3.12 (di-effect)" jdkType="Python SDK" />
    <orderEntry type="sourceFolder" forTests="false" />
  </component>
</module>
""",
    )
    _write(
        template_dir / 'runConfigurations' / 'run_policy_fast.xml',
        """<?xml version="1.0" encoding="UTF-8"?>
<component name="ProjectRunConfigurationManager">
  <configuration name="python -m scripts.run.run_policy --mode fast" type="PythonConfigurationType" factoryName="Python">
    <module name="di-effect" />
    <option name="WORKING_DIRECTORY" value="$PROJECT_DIR$" />
    <option name="SCRIPT_NAME" value="scripts.run.run_policy" />
    <option name="PARAMETERS" value="--mode fast" />
    <option name="MODULE_MODE" value="true" />
    <method v="2" />
  </configuration>
</component>
""",
    )
    _write(
        template_dir / 'runConfigurations' / 'run_mypy.xml',
        """<?xml version="1.0" encoding="UTF-8"?>
<component name="ProjectRunConfigurationManager">
  <configuration name="python -m scripts.run.run_mypy --no-daemon" type="PythonConfigurationType" factoryName="Python">
    <module name="di-effect" />
    <option name="WORKING_DIRECTORY" value="$PROJECT_DIR$" />
    <option name="SCRIPT_NAME" value="scripts.run.run_mypy" />
    <option name="PARAMETERS" value="--no-daemon" />
    <option name="MODULE_MODE" value="true" />
    <method v="2" />
  </configuration>
</component>
""",
    )
    _write(
        template_dir / 'runConfigurations' / 'run_policy_fast_changed_only.xml',
        """<?xml version="1.0" encoding="UTF-8"?>
<component name="ProjectRunConfigurationManager">
  <configuration name="python -m scripts.run.run_policy --mode fast --changed-only" type="PythonConfigurationType" factoryName="Python">
    <module name="di-effect" />
    <option name="WORKING_DIRECTORY" value="$PROJECT_DIR$" />
    <option name="SCRIPT_NAME" value="scripts.run.run_policy" />
    <option name="PARAMETERS" value="--mode fast --changed-only" />
    <option name="MODULE_MODE" value="true" />
    <method v="2" />
  </configuration>
</component>
""",
    )
    _write(
        template_dir / 'runConfigurations' / 'run_ruff_check.xml',
        """<?xml version="1.0" encoding="UTF-8"?>
<component name="ProjectRunConfigurationManager">
  <configuration name="python -m ruff check repo" type="PythonConfigurationType" factoryName="Python">
    <module name="di-effect" />
    <option name="WORKING_DIRECTORY" value="$PROJECT_DIR$" />
    <option name="SCRIPT_NAME" value="ruff" />
    <option name="PARAMETERS" value="check packages scripts tests examples tools docs conftest.py sitecustomize.py" />
    <option name="MODULE_MODE" value="true" />
    <method v="2" />
  </configuration>
</component>
""",
    )
    _write(
        template_dir / 'runConfigurations' / 'run_tests_fast.xml',
        """<?xml version="1.0" encoding="UTF-8"?>
<component name="ProjectRunConfigurationManager">
  <configuration name="python -m scripts.run.run_tests --fast" type="PythonConfigurationType" factoryName="Python">
    <module name="di-effect" />
    <option name="WORKING_DIRECTORY" value="$PROJECT_DIR$" />
    <option name="SCRIPT_NAME" value="scripts.run.run_tests" />
    <option name="PARAMETERS" value="--fast" />
    <option name="MODULE_MODE" value="true" />
    <method v="2" />
  </configuration>
</component>
""",
    )
    _write(
        template_dir / 'runConfigurations' / 'run_changed_tests.xml',
        """<?xml version="1.0" encoding="UTF-8"?>
<component name="ProjectRunConfigurationManager">
  <configuration name="python -m scripts.run.run_changed_tests --working-tree-scope" type="PythonConfigurationType" factoryName="Python">
    <module name="di-effect" />
    <option name="WORKING_DIRECTORY" value="$PROJECT_DIR$" />
    <option name="SCRIPT_NAME" value="scripts.run.run_changed_tests" />
    <option name="PARAMETERS" value="--working-tree-scope" />
    <option name="MODULE_MODE" value="true" />
    <method v="2" />
  </configuration>
</component>
""",
    )
    _write(
        template_dir / 'runConfigurations' / 'run_ty.xml',
        """<?xml version="1.0" encoding="UTF-8"?>
<component name="ProjectRunConfigurationManager">
  <configuration name="python -m scripts.run.run_ty" type="PythonConfigurationType" factoryName="Python">
    <module name="di-effect" />
    <option name="WORKING_DIRECTORY" value="$PROJECT_DIR$" />
    <option name="SCRIPT_NAME" value="scripts.run.run_ty" />
    <option name="PARAMETERS" value="" />
    <option name="MODULE_MODE" value="true" />
    <method v="2" />
  </configuration>
</component>
""",
    )
    _write(
        template_dir / 'runConfigurations' / 'run_mcp_ai_install.xml',
        """<?xml version="1.0" encoding="UTF-8"?>
<component name="ProjectRunConfigurationManager">
  <configuration name="python -m scripts.run.run_mcp_cli install --clients ai --profile agentic-memory --skip-pycharm" type="PythonConfigurationType" factoryName="Python">
    <module name="di-effect" />
    <option name="WORKING_DIRECTORY" value="$PROJECT_DIR$" />
    <option name="SCRIPT_NAME" value="scripts.run.run_mcp_cli" />
    <option name="PARAMETERS" value="install --clients ai --profile agentic-memory --skip-pycharm" />
    <option name="MODULE_MODE" value="true" />
    <method v="2" />
  </configuration>
</component>
""",
    )
    _write(
        template_dir / 'runConfigurations' / 'run_mcp_ai_smoke.xml',
        """<?xml version="1.0" encoding="UTF-8"?>
<component name="ProjectRunConfigurationManager">
  <configuration name="python -m scripts.run.run_mcp_smoke --use-ai-config" type="PythonConfigurationType" factoryName="Python">
    <module name="di-effect" />
    <option name="WORKING_DIRECTORY" value="$PROJECT_DIR$" />
    <option name="SCRIPT_NAME" value="scripts.run.run_mcp_smoke" />
    <option name="PARAMETERS" value="--use-ai-config" />
    <option name="MODULE_MODE" value="true" />
    <method v="2" />
  </configuration>
</component>
""",
    )
    _write(
        template_dir / 'runConfigurations' / 'run_mcp_junie_install.xml',
        """<?xml version="1.0" encoding="UTF-8"?>
<component name="ProjectRunConfigurationManager">
  <configuration name="python -m scripts.run.run_mcp_cli install --clients junie --profile agentic-memory --skip-pycharm" type="PythonConfigurationType" factoryName="Python">
    <module name="di-effect" />
    <option name="WORKING_DIRECTORY" value="$PROJECT_DIR$" />
    <option name="SCRIPT_NAME" value="scripts.run.run_mcp_cli" />
    <option name="PARAMETERS" value="install --clients junie --profile agentic-memory --skip-pycharm" />
    <option name="MODULE_MODE" value="true" />
    <method v="2" />
  </configuration>
</component>
""",
    )
    _write(
        template_dir / 'runConfigurations' / 'run_mcp_junie_smoke.xml',
        """<?xml version="1.0" encoding="UTF-8"?>
<component name="ProjectRunConfigurationManager">
  <configuration name="python -m scripts.run.run_mcp_smoke --use-junie-config" type="PythonConfigurationType" factoryName="Python">
    <module name="di-effect" />
    <option name="WORKING_DIRECTORY" value="$PROJECT_DIR$" />
    <option name="SCRIPT_NAME" value="scripts.run.run_mcp_smoke" />
    <option name="PARAMETERS" value="--use-junie-config" />
    <option name="MODULE_MODE" value="true" />
    <method v="2" />
  </configuration>
</component>
""",
    )
    _write(
        template_dir / 'runConfigurations' / 'run_mcp_doctor.xml',
        """<?xml version="1.0" encoding="UTF-8"?>
<component name="ProjectRunConfigurationManager">
  <configuration name="python -m scripts.run.run_mcp_cli doctor" type="PythonConfigurationType" factoryName="Python">
    <module name="di-effect" />
    <option name="WORKING_DIRECTORY" value="$PROJECT_DIR$" />
    <option name="SCRIPT_NAME" value="scripts.run.run_mcp_cli" />
    <option name="PARAMETERS" value="doctor" />
    <option name="MODULE_MODE" value="true" />
    <method v="2" />
  </configuration>
</component>
""",
    )
    _write(
        template_dir / 'ruff.xml',
        """<?xml version="1.0" encoding="UTF-8"?>
<project version="4">
  <component name="RuffConfigService">
    <option name="useRuffServer" value="true" />
  </component>
</project>
""",
    )
    _write(
        template_dir / 'inspectionProfiles' / 'profiles_settings.xml',
        """<?xml version="1.0" encoding="UTF-8"?>
<component name="InspectionProjectProfileManager">
  <settings>
    <option name="PROJECT_PROFILE" value="Project Default" />
    <option name="USE_PROJECT_PROFILE" value="true" />
    <version value="1.0" />
  </settings>
</component>
""",
    )
    _write(
        template_dir / 'inspectionProfiles' / 'Project_Default.xml',
        """<?xml version="1.0" encoding="UTF-8"?>
<component name="InspectionProjectProfileManager">
  <profile version="1.0" is_locked="true">
    <option name="myName" value="Project Default" />
    <inspection_tool class="SpellCheckingInspection" enabled="false" level="TYPO" enabled_by_default="false" />
  </profile>
</component>
""",
    )
    _write(
        template_dir / 'inspectionProfiles' / 'Python_3_6_Compatibility.xml',
        """<?xml version="1.0" encoding="UTF-8"?>
<component name="InspectionProjectProfileManager">
  <profile version="1.0" is_locked="true">
    <option name="myName" value="Python 3.6 Compatibility" />
    <inspection_tool class="PyCompatibilityInspection" enabled="true" level="WARNING" enabled_by_default="true">
      <option name="ourVersions">
        <value>
          <list size="1">
            <item index="0" class="java.lang.String" itemvalue="3.6" />
          </list>
        </value>
      </option>
    </inspection_tool>
  </profile>
</component>
""",
    )
    _write(
        template_dir / 'junie.xml',
        """<?xml version="1.0" encoding="UTF-8"?>
<project version="4">
  <component name="JunieProject"><![CDATA[{
  "guidelinesPath": "AGENTS.md"
}]]></component>
</project>
""",
    )
    _write(
        template_dir / 'JunieProjectTechnologies.xml',
        """<?xml version="1.0" encoding="UTF-8"?>
<project version="4">
  <component name="JunieProjectTechnologies">
    <option name="explicitlyEnabledTechs">
      <set>
        <option value="junie.python" />
      </set>
    </option>
  </component>
</project>
""",
    )
    _write(
        idea_dir / 'ruff.xml',
        '<project version="4"><component name="RuffConfigService"><option name="staleRuff" value="true" /></component></project>\n',
    )
    _write(
        idea_dir / 'MypyPlugin.xml',
        '<project version="4"><component name="MypySettings" /></project>\n',
    )
    _write(
        idea_dir / 'codeStyles' / 'codeStyleConfig.xml',
        '<component name="ProjectCodeStyleConfiguration"><state /></component>\n',
    )
    _write(
        idea_dir / 'codeStyles' / 'Project.xml',
        """<project version="4">
  <component name="ProjectCodeStyleConfiguration">
    <code_scheme name="Project">
      <codeStyleSettings language="Python">
        <option name="RIGHT_MARGIN" value="88" />
      </codeStyleSettings>
    </code_scheme>
  </component>
</project>
""",
    )
    _write(
        idea_dir / 'inspectionProfiles' / 'profiles_settings.xml',
        '<component name="InspectionProjectProfileManager"><settings /></component>\n',
    )
    _write(
        idea_dir / 'inspectionProfiles' / 'Project_Default.xml',
        '<component name="InspectionProjectProfileManager"><profile version="1.0"><option name="myName" value="Local Drift" /></profile></component>\n',
    )
    _write(
        idea_dir / 'junie.xml',
        """<?xml version="1.0" encoding="UTF-8"?>
<project version="4">
  <component name="JunieProject"><![CDATA[{
  "questionFrequencyLevel": "AskWhenNeeded",
  "guidelinesPath": "rules\\\\guidelines.md"
}]]></component>
</project>
""",
    )
    _write(
        idea_dir / 'JunieProjectTechnologies.xml',
        """<?xml version="1.0" encoding="UTF-8"?>
<project version="4">
  <component name="JunieProjectTechnologies">
    <option name="explicitlyEnabledTechs">
      <set>
        <option value="junie.js" />
      </set>
    </option>
  </component>
</project>
""",
    )

    monkeypatch.setattr(sync, 'repo_root', lambda: root)
    monkeypatch.setattr(sync, 'get_ruff_line_length', lambda _root: 100)
    monkeypatch.setattr(sync, 'get_python_default', lambda _root: '3.12')

    code = sync._run(  # noqa: SLF001
        SimpleNamespace(
            check=False,
            ide_dir='.idea',
            sdk_name=None,
            ruff_mode='global',
            ruff_path=None,
            mypy_path=None,
            run_on_save=False,
        )
    )

    updated = (idea_dir / 'di-effect.iml').read_text(encoding='utf-8')
    modules = (idea_dir / 'modules.xml').read_text(encoding='utf-8')
    vcs = (idea_dir / 'vcs.xml').read_text(encoding='utf-8')
    run_config = (idea_dir / 'runConfigurations' / 'run_policy_fast.xml').read_text(
        encoding='utf-8'
    )
    mypy_run_config = (idea_dir / 'runConfigurations' / 'run_mypy.xml').read_text(encoding='utf-8')
    changed_only_run_config = (
        idea_dir / 'runConfigurations' / 'run_policy_fast_changed_only.xml'
    ).read_text(encoding='utf-8')
    ruff_run_config = (idea_dir / 'runConfigurations' / 'run_ruff_check.xml').read_text(
        encoding='utf-8'
    )
    tests_run_config = (idea_dir / 'runConfigurations' / 'run_tests_fast.xml').read_text(
        encoding='utf-8'
    )
    changed_tests_run_config = (idea_dir / 'runConfigurations' / 'run_changed_tests.xml').read_text(
        encoding='utf-8'
    )
    ty_run_config = (idea_dir / 'runConfigurations' / 'run_ty.xml').read_text(encoding='utf-8')
    mcp_ai_install_config = (idea_dir / 'runConfigurations' / 'run_mcp_ai_install.xml').read_text(
        encoding='utf-8'
    )
    mcp_ai_smoke_config = (idea_dir / 'runConfigurations' / 'run_mcp_ai_smoke.xml').read_text(
        encoding='utf-8'
    )
    mcp_junie_install_config = (
        idea_dir / 'runConfigurations' / 'run_mcp_junie_install.xml'
    ).read_text(encoding='utf-8')
    mcp_junie_smoke_config = (idea_dir / 'runConfigurations' / 'run_mcp_junie_smoke.xml').read_text(
        encoding='utf-8'
    )
    mcp_doctor_config = (idea_dir / 'runConfigurations' / 'run_mcp_doctor.xml').read_text(
        encoding='utf-8'
    )
    ruff_settings = (idea_dir / 'ruff.xml').read_text(encoding='utf-8')
    inspection_profile = (idea_dir / 'inspectionProfiles' / 'Project_Default.xml').read_text(
        encoding='utf-8'
    )
    compatibility_profile = (
        idea_dir / 'inspectionProfiles' / 'Python_3_6_Compatibility.xml'
    ).read_text(encoding='utf-8')
    junie_settings = (idea_dir / 'junie.xml').read_text(encoding='utf-8')
    junie_technologies = (idea_dir / 'JunieProjectTechnologies.xml').read_text(encoding='utf-8')

    assert code == 0
    assert 'packages/di-effect-stdlib/src' in updated
    assert 'packages/di-effect-tooling/src' in updated
    assert 'file://$MODULE_DIR$/scripts' in updated
    assert 'file://$MODULE_DIR$/tests' in updated
    assert 'jdkName="Python 3.12 (di-effect)"' in updated
    assert 'RIGHT_MARGIN" value="100"' in (idea_dir / 'codeStyles' / 'Project.xml').read_text(
        encoding='utf-8'
    )
    assert '$PROJECT_DIR$/.idea/di-effect.iml' in modules
    assert 'VcsDirectoryMappings' in vcs
    assert 'vcs="Git"' in vcs
    assert 'WORKING_DIRECTORY' in run_config
    assert '$PROJECT_DIR$' in run_config
    assert 'scripts.run.run_mypy' in mypy_run_config
    assert '--no-daemon' in mypy_run_config
    assert '--changed-only' in changed_only_run_config
    assert 'ruff' in ruff_run_config
    assert (
        'check packages scripts tests examples tools docs conftest.py sitecustomize.py'
        in ruff_run_config
    )
    assert 'scripts.run.run_tests' in tests_run_config
    assert '--fast' in tests_run_config
    assert 'scripts.run.run_changed_tests' in changed_tests_run_config
    assert '--working-tree-scope' in changed_tests_run_config
    assert 'scripts.run.run_ty' in ty_run_config
    assert 'scripts.run.run_mcp_cli' in mcp_ai_install_config
    assert '--clients ai --profile agentic-memory --skip-pycharm' in mcp_ai_install_config
    assert 'scripts.run.run_mcp_smoke' in mcp_ai_smoke_config
    assert '--use-ai-config' in mcp_ai_smoke_config
    assert 'scripts.run.run_mcp_cli' in mcp_junie_install_config
    assert '--clients junie --profile agentic-memory --skip-pycharm' in mcp_junie_install_config
    assert 'scripts.run.run_mcp_smoke' in mcp_junie_smoke_config
    assert '--use-junie-config' in mcp_junie_smoke_config
    assert 'scripts.run.run_mcp_cli' in mcp_doctor_config
    assert 'doctor' in mcp_doctor_config
    assert 'staleRuff' not in ruff_settings
    assert 'Local Drift' not in inspection_profile
    assert 'Project Default' in inspection_profile
    assert 'Python 3.6 Compatibility' in compatibility_profile
    assert 'itemvalue="3.6"' in compatibility_profile
    assert 'guidelinesPath' in junie_settings
    assert 'AGENTS.md' in junie_settings
    assert 'rules\\\\guidelines.md' not in junie_settings
    assert 'questionFrequencyLevel' in junie_settings
    assert 'AskWhenNeeded' in junie_settings
    assert 'NeverAsk' not in junie_settings
    assert 'junie.python' in junie_technologies
    assert 'junie.js' not in junie_technologies
    assert '--changed-only' in changed_only_run_config
    assert 'ruff' in ruff_run_config
    assert (
        'check packages scripts tests examples tools docs conftest.py sitecustomize.py'
        in ruff_run_config
    )


def test_run_syncs_additional_top_level_template_files(tmp_path: Path, monkeypatch):
    template_dir = tmp_path / '.config' / 'ide' / 'pycharm'
    idea_dir = tmp_path / '.idea'
    changed: List[str] = []
    _write(
        template_dir / 'JunieProjectTechnologies.xml',
        """<?xml version="1.0" encoding="UTF-8"?>
<project version="4">
  <component name="JunieProjectTechnologies">
    <option name="explicitlyEnabledTechs">
      <set>
        <option value="junie.python" />
      </set>
    </option>
  </component>
</project>
""",
    )
    _write(
        idea_dir / 'JunieProjectTechnologies.xml',
        """<?xml version="1.0" encoding="UTF-8"?>
<project version="4">
  <component name="JunieProjectTechnologies">
    <option name="explicitlyEnabledTechs">
      <set>
        <option value="junie.js" />
      </set>
    </option>
  </component>
</project>
""",
    )

    sync._sync_additional_top_level_template_files(  # noqa: SLF001
        template_dir,
        idea_dir,
        managed_names={'project.iml', 'junie.xml'},
        check=False,
        changed=changed,
    )

    junie_technologies = (idea_dir / 'JunieProjectTechnologies.xml').read_text(encoding='utf-8')

    assert str(idea_dir / 'JunieProjectTechnologies.xml') in changed
    assert 'junie.python' in junie_technologies
    assert 'junie.js' not in junie_technologies


def test_emit_sync_result_reports_out_of_date_files(monkeypatch):
    emitted = []
    monkeypatch.setattr(sync, 'emit_line', lambda *parts, **_kwargs: emitted.append(parts[0]))

    code = sync._emit_sync_result(  # noqa: SLF001
        check=True,
        changed=[
            'C:/repo/.idea/junie.xml',
            'C:/repo/.idea/JunieProjectTechnologies.xml',
        ],
    )

    assert code == 1
    assert emitted == [
        'IDE settings are out of date:',
        '- C:/repo/.idea/junie.xml',
        '- C:/repo/.idea/JunieProjectTechnologies.xml',
        'Run scripts/sync/sync_ide_settings.py or python -m scripts.run.run_ide_apply',
    ]

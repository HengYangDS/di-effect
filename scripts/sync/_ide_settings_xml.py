"""XML helpers for IDE settings sync.

Responsibility: Parse and rewrite small PyCharm XML fragments used by the sync script.
Usage: Import private helpers from `scripts.sync.sync_ide_settings`.
Boundary: XML tree manipulation only; no filesystem traversal or CLI orchestration.
"""

# ============================================================================
# Imports
# ============================================================================

import io
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Optional

# ============================================================================
# Helpers
# ============================================================================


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

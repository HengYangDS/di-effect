"""XML helpers for IDE settings sync."""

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
    """Serialize one ElementTree to IntelliJ-friendly XML."""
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
    """Find one IntelliJ component node by name."""
    for component in root.findall('component'):
        if component.get('name') == name:
            return component
    if not create:
        return None
    component = ET.SubElement(root, 'component')
    component.set('name', name)
    return component


def _set_option(component: ET.Element, name: str, value: str) -> None:
    """Set or create one IntelliJ option node."""
    for option in component.findall('option'):
        if option.get('name') == name:
            option.set('value', value)
            return
    option = ET.SubElement(component, 'option')
    option.set('name', name)
    option.set('value', value)


def _remove_option(component: ET.Element, name: str) -> None:
    """Remove one IntelliJ option node when present."""
    for option in list(component.findall('option')):
        if option.get('name') == name:
            component.remove(option)


serialize = _serialize
parse_xml = _parse_xml
find_component = _find_component
set_option = _set_option
remove_option = _remove_option

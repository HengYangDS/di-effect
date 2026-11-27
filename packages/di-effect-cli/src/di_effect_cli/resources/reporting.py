"""Resource check reporting.

Responsibility: emit resource workflow lines and check outcomes for terminal users.
Usage: import from resource workflows and checks that report to the terminal.
Boundary: output only; no validation, scanning or filesystem access.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from collections.abc import Sequence
from typing import TextIO

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_stdlib.config.env import get_env_bool
from di_effect_stdlib.logging.formatting import format_json_message
from di_effect_stdlib.logging.output import ConsoleOutput

# ============================================================================
# Types and Constants
# ============================================================================

LOG_JSON_ENV = "DI_EFFECT_LOG_JSON"
_OUTPUT_NAME = "di-effect.cli"

# ============================================================================
# Public API
# ============================================================================


def emit_line(message: object) -> None:
    """Emit one workflow line through the product console output."""
    text = str(message)
    log_json = _log_json()
    if "\n" in text and not log_json:
        _write(sys.stdout, text)
        return
    if log_json not in _OUTPUTS:
        _OUTPUTS[log_json] = ConsoleOutput(name=_OUTPUT_NAME, json_output=log_json)
    _OUTPUTS[log_json].log("info", text)


def emit_check_error(title: str, *, reason: str) -> None:
    """Write one fatal check error line to standard error."""
    reason_text = str(reason).strip().rstrip(".")
    text = f"{title} error: {reason_text}." if reason_text else f"{title} error."
    _write(sys.stderr, format_json_message(text, "info", {}) if _log_json() else text)


def emit_issue_check_outcome(
    title: str,
    *,
    issues: Sequence[str],
    rows: Sequence[tuple[str, object]] = (),
    hint: str | None = None,
    issue_title: str = "Issues",
    success_title: str | None = None,
) -> int:
    """Report one issue-list check outcome and return its exit code."""
    if not issues:
        emit_line(f"{success_title or title} passed.")
        return 0
    sections: list[dict[str, object]] = [
        {
            "title": "Summary",
            "rows": [
                {"label": label, "value": value}
                for label, value in (("Status", "failed"), *rows, ("Issues", len(issues)))
            ],
        },
        {"title": issue_title, "bullets": [str(issue) for issue in issues]},
    ]
    if hint:
        sections.append({"title": "Hint", "bullets": [hint]})
    text = "\n\n".join(
        [f"{title}\n{'=' * len(title)}", *(_render_section(section) for section in sections)]
    )
    if _log_json():
        fields = {
            "report_type": "check_failure",
            "report_title": title,
            "report_sections": sections,
        }
        text = format_json_message(text, "error", fields)
    _write(sys.stdout, text)
    return 1


# ============================================================================
# Private Helpers
# ============================================================================


def _log_json() -> bool:
    """Return whether the environment selects JSON log output."""
    try:
        return get_env_bool(LOG_JSON_ENV, default=False)
    except ConfigError:
        return False


def _write(stream: TextIO, text: str) -> None:
    """Write one text block and flush the stream."""
    stream.write(f"{text}\n")
    stream.flush()


def _render_section(section: dict[str, object]) -> str:
    """Render one report section as a title, aligned rows and bullets."""
    lines = [str(section["title"])]
    rows = section.get("rows")
    if isinstance(rows, list):
        width = max(len(row["label"]) for row in rows)
        lines.extend(f"  {row['label'].ljust(width)} : {row['value']}" for row in rows)
    bullets = section.get("bullets")
    for bullet in bullets if isinstance(bullets, list) else ():
        first, *rest = str(bullet).strip().splitlines() or [""]
        if first or rest:
            lines.append(f"  - {first}")
            lines.extend(f"    {part}" for part in rest)
    return "\n".join(lines)


# ============================================================================
# Module State
# ============================================================================

_OUTPUTS: dict[bool, ConsoleOutput] = {}

#!/usr/bin/env python
"""Update design-doc line counts in docs/ssot README and core status."""

from pathlib import Path
import argparse
import re
import sys
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional


PIPE = "\u2502"
BRANCH = "\u251c\u2500\u2500"
END = "\u2514\u2500\u2500"


def line_count(path: Path) -> int:
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        return sum(1 for _ in handle)


def sum_lines(paths: Iterable[Path]) -> int:
    total = 0
    for path in paths:
        total += line_count(path)
    return total


def replace_first_line_marker(line: str, marker: str, new_count: int) -> str:
    match = re.search(r"(\d+)(?=\s*" + re.escape(marker) + r")", line)
    if not match:
        return line
    start, end = match.span(1)
    return line[:start] + str(new_count) + line[end:]


def update_table_line_count(line: str, new_count: object, column_index: int = 1) -> str:
    parts = [part.strip() for part in line.strip().strip("|").split("|")]
    if len(parts) <= column_index:
        return line
    parts[column_index] = str(new_count)
    return "| " + " | ".join(parts) + " |"


def update_readme(readme_path: Path, counts: Dict[str, Dict[str, int]], write: bool) -> bool:
    if not readme_path.exists():
        return False
    content = readme_path.read_text(encoding="utf-8")
    lines = content.splitlines()

    core_counts = counts["core"]
    guide_counts = counts["guides"]
    data_platform_counts = counts["data_platform"]
    totals = counts["totals"]

    # Pass 1: update tree block using section context.
    section = None
    sub_section = None
    data_platform_subdir = None
    for idx, line in enumerate(lines):
        if f"{BRANCH} core/" in line:
            section = "core"
            sub_section = None
        elif f"{BRANCH} guides/" in line:
            section = "guides"
            sub_section = None
        elif f"{BRANCH} adr/" in line:
            section = "adr"
            sub_section = None
        elif f"{BRANCH} planning/" in line:
            section = "planning"
            sub_section = None
        elif f"{END} archives/" in line or f"{BRANCH} archives/" in line:
            section = "archives"
            sub_section = None

        if section == "guides" and "data-platform/" in line:
            sub_section = "data-platform"
            data_platform_subdir = None
        elif (
            section == "guides"
            and line.lstrip().startswith(f"{PIPE} {BRANCH}")
            and "data-platform/" not in line
        ):
            sub_section = None
            data_platform_subdir = None

        if (
            line.lstrip().startswith(f"{PIPE} {BRANCH}")
            or line.lstrip().startswith(f"{PIPE} {END}")
        ):
            match = re.search(r"\u2500\u2500\s+([^\s]+\.md)", line)
            if match:
                filename = match.group(1)
                if section == "core" and filename in core_counts:
                    lines[idx] = replace_first_line_marker(line, "lines", core_counts[filename])
                elif section == "guides" and sub_section is None and filename in guide_counts:
                    lines[idx] = replace_first_line_marker(line, "lines", guide_counts[filename])
                elif section == "planning" and filename == "README.md":
                    lines[idx] = replace_first_line_marker(
                        line, "lines", totals["planning_readme_lines"]
                    )

        if sub_section == "data-platform":
            if (
                line.lstrip().startswith(f"{PIPE} {PIPE} {BRANCH}")
                or line.lstrip().startswith(f"{PIPE} {PIPE} {END}")
            ):
                dir_match = re.search(r"\u2500\u2500\s+([^\s]+/)", line)
                if dir_match:
                    data_platform_subdir = dir_match.group(1).rstrip("/")
                else:
                    data_platform_subdir = None
                match = re.search(r"\u2500\u2500\s+([^\s]+\.md)", line)
                if match:
                    filename = match.group(1)
                    if filename in data_platform_counts:
                        lines[idx] = replace_first_line_marker(
                            line, "lines", data_platform_counts[filename]
                        )

            if (
                line.lstrip().startswith(f"{PIPE} {PIPE} {PIPE} {BRANCH}")
                or line.lstrip().startswith(f"{PIPE} {PIPE} {PIPE} {END}")
            ):
                match = re.search(r"\u2500\u2500\s+([^\s]+\.md)", line)
                if match:
                    filename = match.group(1)
                    key = (
                        f"{data_platform_subdir}/{filename}"
                        if data_platform_subdir
                        else filename
                    )
                    if key in data_platform_counts:
                        lines[idx] = replace_first_line_marker(
                            line, "lines", data_platform_counts[key]
                        )

    # Pass 2: update line counts near explicit file references.
    for idx, line in enumerate(lines):
        for filename, count in core_counts.items():
            token = f"core/{filename}"
            if token in line:
                lines[idx] = replace_first_line_marker(lines[idx], "lines", count)
        for filename, count in guide_counts.items():
            token = f"guides/{filename}"
            if token in line:
                lines[idx] = replace_first_line_marker(lines[idx], "lines", count)

    # Pass 3: update stats table rows.
    for idx, line in enumerate(lines):
        if line.startswith("| Core design (core/)"):
            lines[idx] = update_table_line_count(line, totals["core_files"], column_index=1)
            lines[idx] = update_table_line_count(lines[idx], totals["core_lines"], column_index=2)
        elif line.startswith("| ADR (adr/)"):
            lines[idx] = update_table_line_count(line, totals["adr_files"], column_index=1)
            lines[idx] = update_table_line_count(lines[idx], totals["adr_lines"], column_index=2)
        elif line.startswith("| Developer guides (guides/)"):
            lines[idx] = update_table_line_count(line, totals["guides_files"], column_index=1)
            lines[idx] = update_table_line_count(lines[idx], totals["guides_lines"], column_index=2)
        elif line.startswith("| Planning docs (planning/)"):
            lines[idx] = update_table_line_count(line, totals["planning_files"], column_index=1)
            lines[idx] = update_table_line_count(lines[idx], totals["planning_lines"], column_index=2)
        elif line.startswith("| **Active docs total**"):
            lines[idx] = update_table_line_count(
                line, f"**{totals['active_files']}**", column_index=1
            )
            lines[idx] = update_table_line_count(
                lines[idx], f"**{totals['active_lines']}**", column_index=2
            )

    updated = "\n".join(lines)
    if content.endswith("\n"):
        updated += "\n"
    changed = updated != content
    if changed and write:
        readme_path.write_text(updated, encoding="utf-8")
    return changed


def update_project_status(status_path: Path, counts: Dict[str, Dict[str, int]], write: bool) -> bool:
    if not status_path.exists():
        return False
    content = status_path.read_text(encoding="utf-8")
    lines = content.splitlines()

    core_counts = counts["core"]
    totals = counts["totals"]

    row_counts: Dict[str, Optional[int]] = {
        "00_01_QUICK_START.md": core_counts.get("00_01_QUICK_START.md"),
        "00_02_EXAMPLES_FAQ.md": core_counts.get("00_02_EXAMPLES_FAQ.md"),
        "01_01+01_02": totals["series_01"],
        "02_01+02_02": totals["series_02"],
        "03_01+03_02+03_03": totals["series_03_abc"],
        "03_04+03_05": totals["series_03_de"],
        "04_01+04_02": totals["series_04"],
        "05_IMPLEMENTATION_GUIDE.md": core_counts.get("05_IMPLEMENTATION_GUIDE.md"),
        "adr/README.md": totals["adr_readme_lines"],
        "planning/README.md": totals["planning_readme_lines"],
    }

    for idx, line in enumerate(lines):
        if line.startswith("| [00_01_QUICK_START.md]"):
            lines[idx] = update_table_line_count(line, row_counts["00_01_QUICK_START.md"], column_index=1)
        elif line.startswith("| [00_02_EXAMPLES_FAQ.md]"):
            lines[idx] = update_table_line_count(line, row_counts["00_02_EXAMPLES_FAQ.md"], column_index=1)
        elif "[01_01_LAYERS_DSL.md" in line and "[01_02_CONCURRENCY_GRAPH.md" in line:
            lines[idx] = update_table_line_count(line, row_counts["01_01+01_02"], column_index=1)
        elif "[02_01_CORE_TYPES_SPEC.md" in line and "[02_02_ADVANCED_TYPES.md" in line:
            lines[idx] = update_table_line_count(line, row_counts["02_01+02_02"], column_index=1)
        elif "[03_01_CORE_TYPES_IMPLEMENTATION.md" in line and "[03_02_DI_SYSTEM.md" in line:
            lines[idx] = update_table_line_count(line, row_counts["03_01+03_02+03_03"], column_index=1)
        elif "[03_04_HOOKS_PLUGINS.md" in line and "[03_05_TESTING.md" in line:
            lines[idx] = update_table_line_count(line, row_counts["03_04+03_05"], column_index=1)
        elif "[04_01_COMPILATION_CACHE.md" in line and "[04_02_LIFECYCLE_DIAGNOSTICS.md" in line:
            lines[idx] = update_table_line_count(line, row_counts["04_01+04_02"], column_index=1)
        elif line.startswith("| [05_IMPLEMENTATION_GUIDE.md]"):
            lines[idx] = update_table_line_count(line, row_counts["05_IMPLEMENTATION_GUIDE.md"], column_index=1)
        elif line.startswith("| [adr/README.md]"):
            lines[idx] = update_table_line_count(line, row_counts["adr/README.md"], column_index=1)
        elif line.startswith("| [../planning/README.md]"):
            lines[idx] = update_table_line_count(line, row_counts["planning/README.md"], column_index=1)

    updated = "\n".join(lines)
    if content.endswith("\n"):
        updated += "\n"
    changed = updated != content
    if changed and write:
        status_path.write_text(updated, encoding="utf-8")
    return changed


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Update design-doc line counts in docs/ssot README and core status."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Do not write files; exit 1 if updates are required.",
    )
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[1]
    final_dir = repo_root / "docs" / "ssot"
    if not final_dir.exists():
        print("docs/ssot dir not found.", file=sys.stderr)
        return 2

    core_dir = final_dir / "core"
    guides_dir = final_dir / "guides"
    adr_dir = final_dir / "adr"
    planning_dir = final_dir / "planning"
    archives_dir = final_dir / "archives"
    if not archives_dir.exists():
        archives_dir = final_dir.parent / "archives" / "final"

    core_files = {
        "README.md": core_dir / "README.md",
        "00_PROJECT_STATUS.md": core_dir / "00_PROJECT_STATUS.md",
        "00_01_QUICK_START.md": core_dir / "00_01_QUICK_START.md",
        "00_02_EXAMPLES_FAQ.md": core_dir / "00_02_EXAMPLES_FAQ.md",
        "01_01_LAYERS_DSL.md": core_dir / "01_01_LAYERS_DSL.md",
        "01_02_CONCURRENCY_GRAPH.md": core_dir / "01_02_CONCURRENCY_GRAPH.md",
        "02_01_CORE_TYPES_SPEC.md": core_dir / "02_01_CORE_TYPES_SPEC.md",
        "02_02_ADVANCED_TYPES.md": core_dir / "02_02_ADVANCED_TYPES.md",
        "03_01_CORE_TYPES_IMPLEMENTATION.md": core_dir / "03_01_CORE_TYPES_IMPLEMENTATION.md",
        "03_02_DI_SYSTEM.md": core_dir / "03_02_DI_SYSTEM.md",
        "03_03_UTILITIES.md": core_dir / "03_03_UTILITIES.md",
        "03_04_HOOKS_PLUGINS.md": core_dir / "03_04_HOOKS_PLUGINS.md",
        "03_05_TESTING.md": core_dir / "03_05_TESTING.md",
        "04_01_COMPILATION_CACHE.md": core_dir / "04_01_COMPILATION_CACHE.md",
        "04_02_LIFECYCLE_DIAGNOSTICS.md": core_dir / "04_02_LIFECYCLE_DIAGNOSTICS.md",
        "05_IMPLEMENTATION_GUIDE.md": core_dir / "05_IMPLEMENTATION_GUIDE.md",
        "06_01_OPTIMIZATION_STRATEGY.md": core_dir / "06_01_OPTIMIZATION_STRATEGY.md",
        "06_02_POLICY_ENGINE.md": core_dir / "06_02_POLICY_ENGINE.md",
    }

    guide_files = {
        "README.md": guides_dir / "README.md",
        "QUICK_REFERENCE.md": guides_dir / "QUICK_REFERENCE.md",
        "DEVELOPER_CHEATSHEET.md": guides_dir / "DEVELOPER_CHEATSHEET.md",
        "ENTERPRISE_POSITIONING_AND_EXTENSIBILITY.md": guides_dir
        / "ENTERPRISE_POSITIONING_AND_EXTENSIBILITY.md",
        "01_01_MONAD_DECISION.md": guides_dir / "01_01_MONAD_DECISION.md",
        "GUIDE_ORGANIZATION.md": guides_dir / "GUIDE_ORGANIZATION.md",
        "MIGRATION_GUIDE.md": guides_dir / "MIGRATION_GUIDE.md",
        "DESIGN_STYLE_GUIDE.md": guides_dir / "DESIGN_STYLE_GUIDE.md",
        "CODE_EXAMPLES.md": guides_dir / "CODE_EXAMPLES.md",
        "GLOSSARY.md": guides_dir / "GLOSSARY.md",
        "BENCHMARK_SPEC.md": guides_dir / "BENCHMARK_SPEC.md",
    }

    core_counts = {name: line_count(path) for name, path in core_files.items()}
    guide_counts = {name: line_count(path) for name, path in guide_files.items()}
    data_platform_dir = guides_dir / "data-platform"
    data_platform_files = (
        list(data_platform_dir.rglob("*.md")) if data_platform_dir.exists() else []
    )
    data_platform_counts = {
        path.relative_to(data_platform_dir).as_posix(): line_count(path)
        for path in data_platform_files
    }

    adr_files = list(adr_dir.glob("*.md"))
    adr_lines = sum_lines(adr_files)
    adr_files_count = len(adr_files)

    planning_files = list(planning_dir.glob("*.md"))
    planning_lines = sum_lines(planning_files)
    planning_files_count = len(planning_files)
    planning_readme = planning_dir / "README.md"
    planning_readme_lines = line_count(planning_readme) if planning_readme.exists() else 0

    archives_files = list(archives_dir.rglob("*.md")) if archives_dir.exists() else []
    archives_lines = sum_lines(archives_files)
    archives_files_count = len(archives_files)

    core_lines = sum(core_counts.values())
    guide_lines = sum(guide_counts.values())
    data_platform_lines = sum(data_platform_counts.values())
    guides_lines_total = guide_lines + data_platform_lines
    guides_files_total = len(guide_files) + len(data_platform_files)
    active_lines = core_lines + guides_lines_total + adr_lines + planning_lines
    active_files = len(core_files) + guides_files_total + adr_files_count + planning_files_count

    core_avg = int(round(core_lines / float(len(core_files)))) if core_files else 0
    core_max = max(core_counts.values()) if core_counts else 0

    series_00 = core_counts["00_01_QUICK_START.md"] + core_counts["00_02_EXAMPLES_FAQ.md"]
    series_01 = core_counts["01_01_LAYERS_DSL.md"] + core_counts["01_02_CONCURRENCY_GRAPH.md"]
    series_02 = core_counts["02_01_CORE_TYPES_SPEC.md"] + core_counts["02_02_ADVANCED_TYPES.md"]
    series_03 = (
        core_counts["03_01_CORE_TYPES_IMPLEMENTATION.md"]
        + core_counts["03_02_DI_SYSTEM.md"]
        + core_counts["03_03_UTILITIES.md"]
        + core_counts["03_04_HOOKS_PLUGINS.md"]
        + core_counts["03_05_TESTING.md"]
    )
    series_03_abc = (
        core_counts["03_01_CORE_TYPES_IMPLEMENTATION.md"]
        + core_counts["03_02_DI_SYSTEM.md"]
        + core_counts["03_03_UTILITIES.md"]
    )
    series_03_de = core_counts["03_04_HOOKS_PLUGINS.md"] + core_counts["03_05_TESTING.md"]
    series_04 = core_counts["04_01_COMPILATION_CACHE.md"] + core_counts["04_02_LIFECYCLE_DIAGNOSTICS.md"]

    adr_readme = adr_dir / "README.md"
    adr_readme_lines = line_count(adr_readme) if adr_readme.exists() else 0

    counts = {
        "core": core_counts,
        "guides": guide_counts,
        "data_platform": data_platform_counts,
        "totals": {
            "core_lines": core_lines,
            "core_files": len(core_files),
            "guides_lines": guides_lines_total,
            "guides_files": guides_files_total,
            "adr_lines": adr_lines,
            "adr_files": adr_files_count,
            "planning_lines": planning_lines,
            "planning_files": planning_files_count,
            "planning_readme_lines": planning_readme_lines,
            "archives_lines": archives_lines,
            "archives_files": archives_files_count,
            "active_lines": active_lines,
            "active_files": active_files,
            "core_avg": core_avg,
            "core_max": core_max,
            "series_00": series_00,
            "series_01": series_01,
            "series_02": series_02,
            "series_03": series_03,
            "series_03_abc": series_03_abc,
            "series_03_de": series_03_de,
            "series_04": series_04,
            "adr_readme_lines": adr_readme_lines,
        },
    }

    readme_changed = update_readme(final_dir / "README.md", counts, write=not args.check)
    status_changed = update_project_status(
        core_dir / "00_PROJECT_STATUS.md", counts, write=not args.check
    )

    print("Updated counts:")
    print(f"  core lines: {core_lines}")
    print(f"  guides lines: {guides_lines_total}")
    print(f"  adr lines: {adr_lines}")
    print(f"  planning lines: {planning_lines}")
    print(f"  archives lines: {archives_lines}")
    print(f"  active lines: {active_lines}")

    if args.check and (readme_changed or status_changed):
        print("Design doc counts are out of date. Run scripts/update_design_doc_counts.py")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

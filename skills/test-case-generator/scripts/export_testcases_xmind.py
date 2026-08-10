from __future__ import annotations

import argparse
import json
from collections import OrderedDict
from pathlib import Path
from typing import Any


def normalize_multiline(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        lines = [str(item).strip() for item in value if str(item).strip()]
        return "\\n".join(lines)
    return str(value).strip()


def load_cases(input_path: Path) -> list[dict[str, Any]]:
    payload = json.loads(input_path.read_text(encoding="utf-8"))
    if isinstance(payload, list):
        cases = payload
    elif isinstance(payload, dict) and isinstance(payload.get("testcases"), list):
        cases = payload["testcases"]
    else:
        raise SystemExit("Input JSON must be a list or an object with a 'testcases' list")

    normalized_cases: list[dict[str, Any]] = []
    for index, case in enumerate(cases, start=1):
        if not isinstance(case, dict):
            raise SystemExit(f"Testcase at index {index} is not an object")
        normalized_cases.append(case)
    return normalized_cases


def ordered_group() -> OrderedDict[str, Any]:
    return OrderedDict()


def case_submodule(case: dict[str, Any]) -> str:
    for key in ("子模块", "xmind子模块", "xmind_submodule"):
        value = str(case.get(key, "")).strip()
        if value:
            return value
    module_name = str(case.get("所属模块", "")).strip()
    return module_name or "未分类子模块"


def case_scene(case: dict[str, Any]) -> str:
    for key in ("场景", "xmind场景", "xmind_scene"):
        value = str(case.get(key, "")).strip()
        if value:
            return value
    case_type = str(case.get("用例类型", "")).strip()
    return case_type or "功能场景"


def group_cases(cases: list[dict[str, Any]]) -> OrderedDict[str, OrderedDict[str, OrderedDict[str, list[dict[str, Any]]]]]:
    grouped: OrderedDict[str, OrderedDict[str, OrderedDict[str, list[dict[str, Any]]]]] = ordered_group()
    for case in cases:
        module_name = str(case.get("所属模块", "")).strip() or "未命名模块"
        submodule_name = case_submodule(case)
        scene_name = case_scene(case)
        grouped.setdefault(module_name, ordered_group())
        grouped[module_name].setdefault(submodule_name, ordered_group())
        grouped[module_name][submodule_name].setdefault(scene_name, [])
        grouped[module_name][submodule_name][scene_name].append(case)
    return grouped


def format_case(case: dict[str, Any], indent: str) -> list[str]:
    title = str(case.get("用例标题", "")).strip()
    steps = normalize_multiline(case.get("步骤", ""))
    expect = normalize_multiline(case.get("预期", ""))
    priority = str(case.get("优先级", "P2")).strip() or "P2"
    return [
        f"{indent}├── [标题]: {title}",
        f"{indent}├── [步骤]: {steps}",
        f"{indent}├── [预期]: {expect}",
        f"{indent}└── [优先级]: {priority}",
    ]


def render_xmind_outline(cases: list[dict[str, Any]]) -> str:
    lines: list[str] = []
    grouped = group_cases(cases)
    module_items = list(grouped.items())
    for module_index, (module_name, submodules) in enumerate(module_items):
        if module_index > 0:
            lines.append("")
        lines.append(module_name)
        submodule_items = list(submodules.items())
        for submodule_index, (submodule_name, scenes) in enumerate(submodule_items):
            submodule_branch = "└──" if submodule_index == len(submodule_items) - 1 else "├──"
            scene_indent = "    " if submodule_branch == "└──" else "│   "
            lines.append(f"{submodule_branch} {submodule_name}")

            scene_items = list(scenes.items())
            for scene_index, (scene_name, scene_cases) in enumerate(scene_items):
                scene_branch = "└──" if scene_index == len(scene_items) - 1 else "├──"
                case_indent = f"{scene_indent}{'    ' if scene_branch == '└──' else '│   '}"
                lines.append(f"{scene_indent}{scene_branch} {scene_name}")
                for case_index, case in enumerate(scene_cases):
                    block_indent = case_indent if case_index == len(scene_cases) - 1 else case_indent
                    lines.extend(format_case(case, block_indent))
        
    return "\n".join(lines).rstrip() + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Export testcases to an XMind-like outline text file")
    parser.add_argument("--input-json", required=True, help="Path to testcase JSON file")
    parser.add_argument("--output", required=True, help="Path to output outline file")
    args = parser.parse_args()

    input_path = Path(args.input_json).resolve()
    output_path = Path(args.output).resolve()
    if input_path.suffix.lower() != ".json":
        raise SystemExit("--input-json must point to a .json file")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    cases = load_cases(input_path)
    output_path.write_text(render_xmind_outline(cases), encoding="utf-8")
    print(str(output_path))


if __name__ == "__main__":
    main()

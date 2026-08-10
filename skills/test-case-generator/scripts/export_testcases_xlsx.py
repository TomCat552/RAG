from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill


HEADERS = [
    "所属产品",
    "所属模块",
    "用例标题",
    "前置条件",
    "优先级",
    "用例类型",
    "步骤",
    "预期",
]

DEFAULT_PRODUCT = "AiLPHA扩展智能安全运营平台_通用(#926)"

HEADER_FILL = PatternFill(fill_type="solid", fgColor="D9EAF7")
HEADER_FONT = Font(bold=True)
WRAP_ALIGNMENT = Alignment(vertical="top", wrap_text=True)
TOP_ALIGNMENT = Alignment(vertical="top")
COLUMN_WIDTHS = {
    "A": 28,
    "B": 20,
    "C": 36,
    "D": 28,
    "E": 10,
    "F": 14,
    "G": 42,
    "H": 42,
}


def normalize_multiline(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        lines = [str(item).strip() for item in value if str(item).strip()]
        return "\n".join(lines)
    return str(value).strip()


def normalize_case(raw_case: dict[str, Any]) -> list[str]:
    return [
        str(raw_case.get("所属产品", DEFAULT_PRODUCT)).strip() or DEFAULT_PRODUCT,
        str(raw_case.get("所属模块", "")).strip(),
        str(raw_case.get("用例标题", "")).strip(),
        str(raw_case.get("前置条件", "无")).strip() or "无",
        str(raw_case.get("优先级", "P2")).strip() or "P2",
        str(raw_case.get("用例类型", "功能测试")).strip() or "功能测试",
        normalize_multiline(raw_case.get("步骤", "")),
        normalize_multiline(raw_case.get("预期", "")),
    ]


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


def build_workbook(cases: list[dict[str, Any]], sheet_name: str) -> Workbook:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = sheet_name

    sheet.append(HEADERS)
    for cell in sheet[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = WRAP_ALIGNMENT

    for case in cases:
        sheet.append(normalize_case(case))

    for column_letter, width in COLUMN_WIDTHS.items():
        sheet.column_dimensions[column_letter].width = width

    for row in sheet.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = WRAP_ALIGNMENT if cell.column in (4, 7, 8) else TOP_ALIGNMENT

    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    return workbook


def main() -> None:
    parser = argparse.ArgumentParser(description="Export testcases to a new XLSX file")
    parser.add_argument("--input-json", required=True, help="Path to testcase JSON file")
    parser.add_argument("--output", required=True, help="Path to output .xlsx file")
    parser.add_argument("--sheet-name", default="用例", help="Worksheet name")
    args = parser.parse_args()

    input_path = Path(args.input_json).resolve()
    output_path = Path(args.output).resolve()
    if input_path.suffix.lower() != ".json":
        raise SystemExit("--input-json must point to a .json file")
    if output_path.suffix.lower() != ".xlsx":
        raise SystemExit("--output must point to a .xlsx file")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    cases = load_cases(input_path)
    workbook = build_workbook(cases, args.sheet_name)
    workbook.save(output_path)

    print(str(output_path))


if __name__ == "__main__":
    main()

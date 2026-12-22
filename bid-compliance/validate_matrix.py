"""Validate a bid-compliance matrix without making a compliance judgment."""

import argparse
from pathlib import Path
import re
import sys


HEADER = ("条款 ID", "原文位置", "响应状态", "证据 ID")


def read_ids(path: Path, prefix: str) -> list[str]:
    ids = []
    seen = set()
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        match = re.fullmatch(rf"## ({prefix}-[0-9]{{3}})[ \t]+\S.*", line)
        if match:
            identifier = match[1]
            if identifier in seen:
                raise ValueError(f"{path.name}: 重复 ID {identifier}")
            ids.append(identifier)
            seen.add(identifier)
    return ids


def read_rows(path: Path) -> list[tuple[str, ...]]:
    rows = []
    for number, raw_line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        line = raw_line.strip()
        if not line:
            continue
        if not line.startswith("|") or not line.endswith("|"):
            raise ValueError(f"{path.name}:{number}: 只接受一张 Markdown 表")
        cells = tuple(cell.strip() for cell in line[1:-1].split("|"))
        if len(cells) != len(HEADER):
            raise ValueError(f"{path.name}:{number}: 矩阵必须有四列")
        rows.append(cells)
    if len(rows) < 2 or rows[0] != HEADER or not all(re.fullmatch(r"-{3,}", cell) for cell in rows[1]):
        raise ValueError(f"{path.name}: 矩阵表头或分隔行不正确")
    return rows[2:]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tender", type=Path)
    parser.add_argument("capabilities", type=Path)
    parser.add_argument("matrix", type=Path)
    args = parser.parse_args()
    try:
        requirements = read_ids(args.tender, "REQ")
        if not requirements:
            raise ValueError(f"{args.tender.name}: 没有条款")
        evidence_ids = set(read_ids(args.capabilities, "EVD"))
        rows = read_rows(args.matrix)
        expected = set(requirements)
        seen = set()
        for identifier, *_ in rows:
            if identifier not in expected:
                raise ValueError(f"额外条款 {identifier}")
            if identifier in seen:
                raise ValueError(f"重复条款 {identifier}")
            seen.add(identifier)
        for identifier in requirements:
            if identifier not in seen:
                raise ValueError(f"缺少条款 {identifier}")
        for expected_id, (actual_id, *_) in zip(requirements, rows, strict=True):
            if actual_id != expected_id:
                raise ValueError(f"条款顺序错误：预期 {expected_id}，实际 {actual_id}")
        for identifier, location, status, evidence in rows:
            expected_location = f"{args.tender.name}#{identifier}"
            if location != expected_location:
                raise ValueError(f"{identifier}: 原文位置应为 {expected_location}")
            if status == "待确认":
                if evidence != "—":
                    raise ValueError(f"{identifier}: 待确认证据列应为 —")
            elif status in {"满足", "不满足"}:
                if evidence in {"", "—"}:
                    raise ValueError(f"{identifier}: {status}缺少证据")
                if evidence not in evidence_ids:
                    raise ValueError(f"{identifier}: 未知证据 {evidence}")
            else:
                raise ValueError(f"{identifier}: 响应状态无效 {status!r}")
    except (OSError, ValueError) as exc:
        print(f"校验失败：{exc}", file=sys.stderr)
        return 1
    print(f"校验通过：{len(requirements)} 条要求。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

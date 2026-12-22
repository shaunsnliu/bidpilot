"""Exercise the same CLI interface available to reviewers."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent
TENDER = ROOT / "fixtures" / "tender.md"
CAPABILITIES = ROOT / "fixtures" / "capabilities.md"
HEADER = "| 条款 ID | 原文位置 | 响应状态 | 证据 ID |"
SEPARATOR = "| --- | --- | --- | --- |"
ROWS = (
    "| REQ-001 | tender.md#REQ-001 | 满足 | EVD-001 |",
    "| REQ-002 | tender.md#REQ-002 | 不满足 | EVD-002 |",
    "| REQ-003 | tender.md#REQ-003 | 待确认 | — |",
)


class ValidateMatrixCLI(unittest.TestCase):
    def run_cli(self, rows=ROWS, *, tender=None, capabilities=None, matrix_text=None):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            matrix = folder / "bid-compliance-matrix.md"
            if matrix_text is None:
                matrix_text = "\n".join((HEADER, SEPARATOR, *rows)) + "\n"
            matrix.write_text(matrix_text, encoding="utf-8")
            tender_path = TENDER
            if tender is not None:
                tender_path = folder / "tender.md"
                tender_path.write_text(tender, encoding="utf-8")
            capabilities_path = CAPABILITIES
            if capabilities is not None:
                capabilities_path = folder / "capabilities.md"
                capabilities_path.write_text(capabilities, encoding="utf-8")
            return subprocess.run(
                [sys.executable, str(ROOT / "validate_matrix.py"), str(tender_path), str(capabilities_path), str(matrix)],
                env={**os.environ, "PYTHONIOENCODING": "utf-8"},
                capture_output=True,
                encoding="utf-8",
                timeout=10,
                check=False,
            )

    def test_accepts_reference_matrix(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("3", result.stdout)

    def test_rejects_missing_requirement(self):
        result = self.run_cli(ROWS[:2])
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("缺少条款 REQ-003", result.stderr)

    def test_rejects_definitive_status_without_evidence(self):
        for status in ("满足", "不满足"):
            with self.subTest(status=status):
                result = self.run_cli((f"| REQ-001 | tender.md#REQ-001 | {status} | — |", *ROWS[1:]))
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("REQ-001", result.stderr)
                self.assertIn("缺少证据", result.stderr)

    def test_enforces_requirement_identity_and_order(self):
        cases = (
            ("重复条款 REQ-001", (*ROWS, ROWS[0])),
            ("额外条款 REQ-004", (*ROWS, "| REQ-004 | tender.md#REQ-004 | 待确认 | — |")),
            ("预期 REQ-001", (ROWS[1], ROWS[0], ROWS[2])),
            ("没有条款", None),
        )
        for diagnostic, rows in cases:
            with self.subTest(diagnostic=diagnostic):
                result = self.run_cli(rows) if rows is not None else self.run_cli(ROWS[:0], tender="")
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn(diagnostic, result.stderr)

    def test_enforces_row_fields(self):
        cases = (
            ("原文位置", "tender.md#REQ-002", "满足", "EVD-001"),
            ("响应状态", "tender.md#REQ-001", "可能满足", "EVD-001"),
            ("未知证据 EVD-999", "tender.md#REQ-001", "满足", "EVD-999"),
            ("待确认证据列", "tender.md#REQ-001", "待确认", "EVD-001"),
        )
        for diagnostic, location, status, evidence in cases:
            with self.subTest(diagnostic=diagnostic):
                row = f"| REQ-001 | {location} | {status} | {evidence} |"
                result = self.run_cli((row, *ROWS[1:]))
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("REQ-001", result.stderr)
                self.assertIn(diagnostic, result.stderr)

    def test_accepts_all_unknown_when_evidence_is_empty(self):
        rows = (
            "| REQ-001 | tender.md#REQ-001 | 待确认 | — |",
            "| REQ-002 | tender.md#REQ-002 | 待确认 | — |",
            ROWS[2],
        )
        result = self.run_cli(rows, capabilities="")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_rejects_duplicate_evidence_ids(self):
        result = self.run_cli(capabilities="## EVD-001 第一份\n## EVD-001 第二份\n")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("重复 ID EVD-001", result.stderr)

    def test_rejects_malformed_matrix(self):
        result = self.run_cli(matrix_text="| 条款 ID | 响应状态 |\n| --- | --- |\n")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("矩阵必须有四列", result.stderr)


if __name__ == "__main__":
    unittest.main()

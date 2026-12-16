#!/usr/bin/env python3
"""Behavior tests for the work-log index generator (Issue #167)."""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "scripts/generate-work-log-index.py"

INDEX_HEADER = (
    "# Work Log Index\n"
    "\n"
    "作業ごとの完了記録の一覧です。\n"
    "\n"
    "| Issue | 記録 | プルリクエスト | 完了日 | 結果 |\n"
    "| --- | --- | --- | --- | --- |\n"
)

# Records whose row in the pre-migration index differs from the row this
# generator produces, measured on main at 805b19ad (13 records). Every
# difference is in the result column only: the hand-edited index wording
# returns to the record's own 結果 text. After the stage-3 migration
# regenerates the index, the differing set becomes empty, which also
# satisfies these assertions (they bound the difference, they do not
# require it to stay).
EXPECTED_RESULT_DIFF_RECORDS = {
    "91-issue91-stage3.md",
    "131-downstream-divergence-inventory.md",
    "134-detect-ignored-managed-files.md",
    "141-ci-shard-rebalance.md",
    "48-codex-cli-version-alignment.md",
    "48-opencode-go-transport-egress-proxy.md",
    "108-work-log-evidence-fields.md",
}
# The one same-day order swap produced by the (date, max pull number,
# path) ordering: the generated order exchanges these two adjacent rows
# relative to the hand-maintained index.
EXPECTED_SWAP_RECORDS = (
    "108-work-log-evidence-fields.md",
    "48-opencode-go-transport-egress-proxy.md",
)


def record_text(issue: int, pulls: list[int], date: str, result: str) -> str:
    pull_field = ", ".join(
        f"[#{number}](https://github.com/rectaris/temp_project/pull/{number})"
        for number in pulls
    )
    return (
        f"# Record {issue}\n"
        "\n"
        f"- Issue: [#{issue}](https://github.com/rectaris/temp_project/issues/{issue})\n"
        f"- プルリクエスト: {pull_field}\n"
        f"- 完了日: {date}\n"
        f"- 結果: {result}\n"
        "\n"
        "## 本文\n"
    )


class GenerateWorkLogIndexTest(unittest.TestCase):
    def run_cli(self, project: Path, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["python3", str(CLI), "--root", str(project), *args],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )

    def make_project(self, base: Path, records: dict[str, str], index: str) -> Path:
        work_log = base / "docs/work-log"
        for relative, text in records.items():
            path = work_log / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        work_log.mkdir(parents=True, exist_ok=True)
        (work_log / "index.md").write_text(index, encoding="utf-8")
        return base

    def test_generation_is_deterministic_and_check_then_passes(self) -> None:
        records = {
            "2026-12/2-second.md": record_text(2, [20], "2026-12-02", "完了"),
            "2026-12/1-first.md": record_text(1, [10], "2026-12-01", "完了"),
        }
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(Path(tmp), records, INDEX_HEADER)
            first = self.run_cli(project)
            self.assertEqual(first.returncode, 0, first.stderr)
            generated_once = (project / "docs/work-log/index.md").read_bytes()
            second = self.run_cli(project)
            self.assertEqual(second.returncode, 0, second.stderr)
            generated_twice = (project / "docs/work-log/index.md").read_bytes()
            self.assertEqual(generated_once, generated_twice)
            checked = self.run_cli(project, "--check")
            self.assertEqual(checked.returncode, 0, checked.stderr)

    def test_rows_sort_by_date_then_max_pull_then_path(self) -> None:
        records = {
            "2026-12/9-b.md": record_text(9, [30], "2026-12-05", "完了"),
            "2026-12/8-a.md": record_text(8, [30], "2026-12-05", "完了"),
            "2026-12/7-c.md": record_text(7, [25, 40], "2026-12-05", "完了"),
            "2026-12/6-d.md": record_text(6, [99], "2026-12-04", "完了"),
        }
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(Path(tmp), records, INDEX_HEADER)
            result = self.run_cli(project)
            self.assertEqual(result.returncode, 0, result.stderr)
            rows = [
                line
                for line in (project / "docs/work-log/index.md")
                .read_text(encoding="utf-8")
                .splitlines()
                if line.startswith("| [#")
            ]
            order = [re.search(r"\((\d{4}-\d{2}/[^)]+)\)", row).group(1) for row in rows]
            self.assertEqual(
                order,
                ["2026-12/6-d.md", "2026-12/8-a.md", "2026-12/9-b.md", "2026-12/7-c.md"],
            )

    def test_check_fails_when_index_is_stale_and_writes_nothing(self) -> None:
        records = {"2026-12/1-first.md": record_text(1, [10], "2026-12-01", "完了")}
        stale_index = INDEX_HEADER + (
            "| [#1](https://github.com/rectaris/temp_project/issues/1) "
            "| [1-first.md](2026-12/1-first.md) "
            "| [#10](https://github.com/rectaris/temp_project/pull/10) "
            "| 2026-12-01 | 古い結果 |\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(Path(tmp), records, stale_index)
            result = self.run_cli(project, "--check")
            self.assertEqual(result.returncode, 1)
            self.assertIn("out of date", result.stderr)
            self.assertEqual(
                (project / "docs/work-log/index.md").read_text(encoding="utf-8"),
                stale_index,
            )

    def test_missing_field_stops_with_filename_and_writes_nothing(self) -> None:
        broken = (
            "# Broken record\n"
            "\n"
            "- Issue: [#3](https://github.com/rectaris/temp_project/issues/3)\n"
            "- プルリクエスト: [#30](https://github.com/rectaris/temp_project/pull/30)\n"
            "- 完了日: 2026-12-03\n"
            "\n"
            "## 本文\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(
                Path(tmp), {"2026-12/3-broken.md": broken}, INDEX_HEADER
            )
            result = self.run_cli(project)
            self.assertEqual(result.returncode, 1)
            self.assertIn("3-broken.md", result.stderr)
            self.assertIn("結果", result.stderr)
            self.assertEqual(
                (project / "docs/work-log/index.md").read_text(encoding="utf-8"),
                INDEX_HEADER,
            )

    def test_invalid_date_stops_with_filename(self) -> None:
        records = {
            "2026-12/4-bad-date.md": record_text(4, [40], "2026-13-40", "完了")
        }
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(Path(tmp), records, INDEX_HEADER)
            result = self.run_cli(project)
            self.assertEqual(result.returncode, 1)
            self.assertIn("4-bad-date.md", result.stderr)

    def test_real_records_generate_only_the_known_migration_difference(self) -> None:
        real_work_log = ROOT / "docs/work-log"
        current_index = (real_work_log / "index.md").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            shutil.copytree(real_work_log, project / "docs/work-log")
            result = self.run_cli(project)
            self.assertEqual(result.returncode, 0, result.stderr)
            generated_index = (project / "docs/work-log/index.md").read_text(
                encoding="utf-8"
            )
            # Deterministic on the real records as well.
            again = self.run_cli(project)
            self.assertEqual(again.returncode, 0, again.stderr)
            self.assertEqual(
                (project / "docs/work-log/index.md").read_text(encoding="utf-8"),
                generated_index,
            )
            checked = self.run_cli(project, "--check")
            self.assertEqual(checked.returncode, 0, checked.stderr)

        def rows_by_record(text: str) -> tuple[list[str], dict[str, str]]:
            order: list[str] = []
            rows: dict[str, str] = {}
            for line in text.splitlines():
                match = re.match(r"\| .* \| \[([^\]]+)\]\(\d{4}-\d{2}/[^)]+\) \|", line)
                if match:
                    order.append(match.group(1))
                    rows[match.group(1)] = line
            return order, rows

        current_order, current_rows = rows_by_record(current_index)
        generated_order, generated_rows = rows_by_record(generated_index)
        # Derive the expected count from the record files themselves
        # (the same YYYY-MM/*.md set the generator collects), so adding
        # a new completion record does not break this test.
        record_count = sum(
            1
            for month_dir in real_work_log.iterdir()
            if month_dir.is_dir() and re.fullmatch(r"\d{4}-\d{2}", month_dir.name)
            for _ in month_dir.glob("*.md")
        )
        self.assertEqual(len(current_order), record_count)
        self.assertEqual(len(generated_order), record_count)
        self.assertEqual(set(current_order), set(generated_order))
        differing = {
            name for name in current_order if current_rows[name] != generated_rows[name]
        }
        self.assertLessEqual(differing, EXPECTED_RESULT_DIFF_RECORDS)
        for name in differing:
            current_cells = [cell.strip() for cell in current_rows[name].split("|")]
            generated_cells = [
                cell.strip() for cell in generated_rows[name].split("|")
            ]
            # Only the result column (the cell before the trailing
            # empty split piece) may differ.
            self.assertEqual(current_cells[:-2], generated_cells[:-2], name)
        # Before the migration the hand-maintained order holds the pair as
        # (first, second) and generation swaps them; after the stage-3
        # regeneration the current index already holds the generated
        # order, so the swap candidate only applies when the old adjacent
        # pair is actually present.
        candidates = [current_order]
        first, second = EXPECTED_SWAP_RECORDS
        first_at = current_order.index(first)
        if first_at + 1 < len(current_order) and current_order[first_at + 1] == second:
            swapped = list(current_order)
            swapped[first_at], swapped[first_at + 1] = second, first
            candidates.append(swapped)
        self.assertIn(generated_order, candidates)


if __name__ == "__main__":
    unittest.main()

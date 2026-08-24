import csv
import tempfile
import unittest
from pathlib import Path

from services.runin_csv_export_service import RuninCsvExportService


class RuninCsvExportServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.export_directory = Path(self.temporary_directory.name) / "exports"
        self.service = RuninCsvExportService(self.export_directory)

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    @staticmethod
    def records():
        return [
            {
                "record_id": f"record-{slot}",
                "tray_cycle_id": "cycle-1",
                "tray_id": "TRAY-001",
                "tray_slot": slot,
                "product_sn": f"C68SN{slot:02d}",
                "product_model": "C68",
                "station_code": "RUNIN_01",
                "source_event_id": "RUNIN_01:3",
                "plc_sequence": 3,
                "attempt_no": 1,
                "is_retest": False,
                "runin_speed_rpm": 42000 + slot,
                "runin_voltage_v": 24.0,
                "runin_temperature_c": 40,
                "runin_current_a": 180,
                "runin_error_code": 0,
                "runin_passed": slot != 10,
                "runin_result_code": 0 if slot != 10 else 1,
                "quality_failures": [] if slot != 10 else ["电流超限"],
                "quality_rule_version": "test-1",
                "judgement_source": "upper_computer",
                "runin_tested_at": "2026-08-24 12:34:56",
                "retest_reason": "",
                "retest_operator": "",
            }
            for slot in range(1, 11)
        ]

    def test_exports_one_bom_csv_with_ten_ordered_records(self) -> None:
        path = self.service.export_tray(list(reversed(self.records())))

        self.assertTrue(path.is_file())
        self.assertEqual(path.parent.name, "26年08月24日")
        self.assertEqual(path.parent.parent.name, "C68")
        self.assertIn("sequence3_attempt1", path.name)
        self.assertTrue(path.read_bytes().startswith(b"\xef\xbb\xbf"))
        with path.open("r", newline="", encoding="utf-8-sig") as csv_file:
            rows = list(csv.reader(csv_file))
        self.assertEqual(len(rows), 11)
        slot_column = rows[0].index("坑位号(tray_slot)")
        result_column = rows[0].index("判定结果(runin_passed)")
        self.assertEqual(
            [int(row[slot_column]) for row in rows[1:]], list(range(1, 11))
        )
        self.assertEqual(rows[1][result_column], "OK")
        self.assertEqual(rows[10][result_column], "NG")

    def test_replay_overwrites_the_same_file_without_duplicates(self) -> None:
        first_path = self.service.export_tray(self.records())
        second_path = self.service.export_tray(self.records())

        self.assertEqual(first_path, second_path)
        self.assertEqual(len(list(self.export_directory.rglob("*.csv"))), 1)

    def test_incomplete_tray_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "坑位1～10"):
            self.service.export_tray(self.records()[:-1])

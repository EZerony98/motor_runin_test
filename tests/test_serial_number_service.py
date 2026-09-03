import unittest

from services.serial_number_service import SerialNumberError, SerialNumberService


class SerialNumberServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.service = SerialNumberService()

    def test_build_sequence_preserves_numeric_width(self) -> None:
        serial_numbers = self.service.build_sequence("MOTOR000123")
        self.assertEqual(serial_numbers[0], "MOTOR000123")
        self.assertEqual(serial_numbers[-1], "MOTOR000132")
        self.assertEqual(len(serial_numbers), 10)

    def test_build_sequence_requires_trailing_number(self) -> None:
        with self.assertRaisesRegex(SerialNumberError, "数字结尾"):
            self.service.build_sequence("MOTOR-ABC")

    def test_validate_batch_rejects_missing_positions(self) -> None:
        with self.assertRaisesRegex(SerialNumberError, "2"):
            self.service.validate_batch(
                ["M91HOH2410601", ""]
                + [f"M91HOH2410{i:03d}" for i in range(3, 11)]
            )

    def test_validate_batch_rejects_duplicates(self) -> None:
        serial_numbers = [
            f"M91HOH2410{i:03d}" for i in range(1, 10)
        ] + ["M91HOH2410001"]
        with self.assertRaisesRegex(SerialNumberError, "重复"):
            self.service.validate_batch(serial_numbers)

    def test_validate_batch_accepts_thirteen_and_fourteen_characters(self) -> None:
        serial_numbers = [
            "M91HOH2410601",
            "M91HOH24106002",
            *[f"M91HOH2410{i:03d}" for i in range(3, 11)],
        ]

        self.assertEqual(
            self.service.validate_batch(serial_numbers), serial_numbers
        )

    def test_validate_batch_reports_invalid_length_positions(self) -> None:
        serial_numbers = [
            f"M91HOH2410{i:03d}" for i in range(1, 11)
        ]
        serial_numbers[0] = "M91HOH2410601M91HOH2410601"
        serial_numbers[4] = "SHORT"

        with self.assertRaisesRegex(
            SerialNumberError, "1（26位）.*5（5位）"
        ):
            self.service.validate_batch(serial_numbers)

"""Export one complete run-in tray result to a Windows-friendly CSV file."""

import csv
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Sequence, Tuple


class RuninCsvExportService:
    """Create one deterministic CSV file for each saved tray result event."""

    COLUMNS: Tuple[Tuple[str, str], ...] = (
        ("record_id", "记录ID(record_id)"),
        ("tray_cycle_id", "托盘批次ID(tray_cycle_id)"),
        ("tray_id", "托盘编号(tray_id)"),
        ("tray_slot", "坑位号(tray_slot)"),
        ("product_sn", "产品SN(product_sn)"),
        ("product_model", "产品型号(product_model)"),
        ("station_code", "测试设备(station_code)"),
        ("source_event_id", "结果事件ID(source_event_id)"),
        ("plc_sequence", "PLC流水号(plc_sequence)"),
        ("attempt_no", "测试次数(attempt_no)"),
        ("is_retest", "是否复测(is_retest)"),
        ("runin_speed_rpm", "转速(r/min)"),
        ("runin_voltage_v", "电压(V)"),
        ("runin_temperature_c", "温度(℃)"),
        ("runin_current_a", "电流(mA)"),
        ("runin_error_code", "报警码(runin_error_code)"),
        ("runin_passed", "判定结果(runin_passed)"),
        ("runin_result_code", "结果代码(runin_result_code)"),
        ("quality_failures", "不合格原因(quality_failures)"),
        ("quality_rule_version", "判定规则版本(quality_rule_version)"),
        ("judgement_source", "判定来源(judgement_source)"),
        ("runin_tested_at", "测试时间(runin_tested_at)"),
        ("retest_reason", "复测原因(retest_reason)"),
        ("retest_operator", "复测操作员(retest_operator)"),
    )

    def __init__(self, export_directory: Path) -> None:
        self.export_directory = Path(export_directory)

    def export_tray(self, records: Sequence[Dict[str, Any]]) -> Path:
        items = sorted(
            (dict(record) for record in records),
            key=lambda record: int(record.get("tray_slot", 0)),
        )
        slots = [int(record.get("tray_slot", 0)) for record in items]
        if slots != list(range(1, 11)):
            raise ValueError("CSV导出必须完整包含坑位1～10")

        target = self._target_path(items[0])
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = target.with_suffix(target.suffix + ".tmp")
        try:
            with temporary_path.open(
                "w", newline="", encoding="utf-8-sig"
            ) as csv_file:
                writer = csv.writer(csv_file)
                writer.writerow([label for _key, label in self.COLUMNS])
                for record in items:
                    writer.writerow(
                        [
                            self._csv_value(key, record.get(key))
                            for key, _label in self.COLUMNS
                        ]
                    )
            temporary_path.replace(target)
        except Exception:
            temporary_path.unlink(missing_ok=True)
            raise
        return target

    def _target_path(self, record: Dict[str, Any]) -> Path:
        tested_at = self._parse_timestamp(record.get("runin_tested_at"))
        model = self._safe_component(
            record.get("product_model") or "unknown_model"
        )
        date_directory = tested_at.strftime("%y年%m月%d日")
        tray_id = self._safe_component(
            record.get("tray_id") or "unknown_tray"
        )
        station = self._safe_component(
            record.get("station_code") or "unknown_station"
        )
        sequence = int(record.get("plc_sequence") or 0)
        attempt = int(record.get("attempt_no") or 1)
        timestamp = tested_at.strftime("%Y%m%d_%H%M%S")
        filename = (
            f"runin_tray{tray_id}_{station}_sequence{sequence}_"
            f"attempt{attempt}_{timestamp}.csv"
        )
        return self.export_directory / model / date_directory / filename

    @staticmethod
    def _parse_timestamp(value: Any) -> datetime:
        text = str(value or "").strip()
        if text:
            try:
                return datetime.fromisoformat(text.replace("Z", "+00:00"))
            except ValueError:
                pass
        return datetime.now()

    @staticmethod
    def _safe_component(value: Any) -> str:
        text = re.sub(
            r"[^\w.-]+", "_", str(value).strip(), flags=re.UNICODE
        )
        return text.strip("._") or "unknown"

    @staticmethod
    def _csv_value(key: str, value: Any) -> Any:
        if key == "runin_passed":
            if value is None:
                return ""
            return "OK" if bool(value) else "NG"
        if key == "is_retest":
            return "是" if bool(value) else "否"
        if key == "quality_failures":
            if isinstance(value, (list, tuple)):
                return "；".join(str(item) for item in value)
            return str(value or "")
        return "" if value is None else value

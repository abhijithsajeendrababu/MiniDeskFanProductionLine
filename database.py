"""Send simulated fan production data to InfluxDB."""

import os
from time import time_ns
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import WriteOptions


class ProductionDatabase:
    def __init__(self):
        load_dotenv(Path(__file__).with_name(".env"))

        token = os.getenv("INFLUX_TOKEN")

        if not token:
            raise ValueError("INFLUX_TOKEN is missing from .env")

        self.session_id = uuid4().hex

        self.client = InfluxDBClient(
            url="http://localhost:8087",
            token=token,
            org="fan-project",
            timeout=3000,
        )

        # Send data in the background to keep the HMI responsive.
        self.writer = self.client.write_api(
            write_options=WriteOptions(
                batch_size=10,
                flush_interval=1000,
                max_retries=2,
                max_close_wait=5000,
            ),
            error_callback=self.report_error,
        )

    @staticmethod
    def report_error(configuration, data, exception):
        print(
            "Database write failed. Check Docker and "
            f"the InfluxDB connection: {exception}"
        )

    def record(self, event, line):
        point = (
            Point("fan_production")
            .tag("line", "A")
            .tag("session", self.session_id)
            .tag("stage", event["stage"])
            .tag("status", event["status"])
            .field("fan_id", event["fan_id"])
            .field("completed", line.completed)
            .field("rejected", line.rejected)
            .field("reason", event["reason"])
            .time(
                int(event["timestamp"] * 1_000_000_000),
                WritePrecision.NS,
            )
        )

        # Record inspection readings once per tested fan.
        if event["stage"] == "Quality inspection":
            point.field(
                "motor_speed_rpm", float(event["motor_speed_rpm"])
            )
            point.field(
                "temperature_c", float(event["temperature_c"])
            )
            point.field(
                "vibration_mm_s", float(event["vibration_mm_s"])
            )

        self.writer.write(
            bucket="fan-production",
            org="fan-project",
            record=point,
        )

    def record_fault(self, line):
        """Record a machine fault separately from product defects."""
        if not line.fault_reason:
            return

        point = (
            Point("fan_machine_events")
            .tag("line", "A")
            .tag("session", self.session_id)
            .tag("machine", "Conveyor")
            .tag("status", "fault")
            .field("reason", line.fault_reason)
            .field("fault_count", 1)
            .field("completed", line.completed)
            .field("rejected", line.rejected)
            .time(time_ns(), WritePrecision.NS)
        )

        if line.current_fan is not None:
            point.field("fan_id", line.current_fan.number)

        self.writer.write(
            bucket="fan-production",
            org="fan-project",
            record=point,
        )

    def close(self):
        self.writer.close()
        self.client.close()
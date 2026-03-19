from __future__ import annotations

import argparse
import glob
import logging
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Iterator, Optional

import mysql.connector
from mysql.connector import MySQLConnection

LOG_PATTERN = re.compile(r"^(?P<timestamp>\d\d:\d\d:\d\d\.\d{6})\s+62\s+(?P<pid_hi>[0-9A-Fa-f]{2})\s+(?P<pid_lo>[0-9A-Fa-f]{2})(?:\s+(?P<a>[0-9A-Fa-f]{2}))?(?:\s+(?P<b>[0-9A-Fa-f]{2}))?")

CELL_PID_RANGE = range(0x1E40, 0x1EA6)  # 7744..7845 inclusive
TEMPERATURE_PID_RANGE = list(range(0x1EAE, 0x1EBE)) + [0x7425]  # original extra PID 29733

CELL_MAP = {pid: index for index, pid in enumerate(CELL_PID_RANGE, start=1)}
TEMPERATURE_MAP = {pid: index for index, pid in enumerate(TEMPERATURE_PID_RANGE, start=1)}


@dataclass
class DecodedRecord:
    timestamp: str
    pid: int
    value: float
    unit: str
    cell: Optional[int] = None
    temperature_sensor: Optional[int] = None


CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS data (
    id INT AUTO_INCREMENT PRIMARY KEY,
    time TIME(6) NOT NULL,
    value FLOAT NOT NULL,
    unit VARCHAR(10) NOT NULL,
    cell INT NULL,
    temperaturgeber INT NULL
)
"""

INSERT_SQL = """
INSERT INTO data (time, value, unit, cell, temperaturgeber)
VALUES (%s, %s, %s, %s, %s)
"""


def get_db_connection() -> MySQLConnection:
    """Create a MySQL connection using environment variables."""
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        database=os.getenv("MYSQL_DATABASE", "battery_data2"),
    )



def ensure_table(connection: MySQLConnection) -> None:
    with connection.cursor() as cursor:
        cursor.execute(CREATE_TABLE_SQL)
    connection.commit()



def iter_log_lines(paths: Iterable[str]) -> Iterator[tuple[str, str]]:
    """Yield (source_file, line) pairs for each input log file."""
    for pattern in paths:
        for file_path in glob.glob(pattern):
            with open(file_path, "r", encoding="utf-8", errors="ignore") as handle:
                for line in handle:
                    yield file_path, line.strip()



def decode_line(line: str) -> Optional[DecodedRecord]:
    match = LOG_PATTERN.match(line)
    if not match:
        return None

    pid = int(match.group("pid_hi") + match.group("pid_lo"), 16)
    timestamp = match.group("timestamp")

    a_hex = match.group("a")
    b_hex = match.group("b")
    if a_hex is None or b_hex is None:
        return None

    a = int(a_hex, 16)
    b = int(b_hex, 16)
    raw_value = (a << 8) + b

    if pid in CELL_MAP:
        # Original project intent: convert raw value to volts, then millivolts.
        voltage_v = raw_value / 4096
        return DecodedRecord(
            timestamp=timestamp,
            pid=pid,
            value=voltage_v * 1000,
            unit="mV",
            cell=CELL_MAP[pid],
        )

    if pid in TEMPERATURE_MAP:
        temperature_c = -(raw_value / 64)
        return DecodedRecord(
            timestamp=timestamp,
            pid=pid,
            value=temperature_c,
            unit="°C",
            temperature_sensor=TEMPERATURE_MAP[pid],
        )

    return None



def insert_records(connection: MySQLConnection, records: Iterable[DecodedRecord]) -> int:
    inserted = 0
    with connection.cursor() as cursor:
        for record in records:
            cursor.execute(
                INSERT_SQL,
                (
                    record.timestamp,
                    record.value,
                    record.unit,
                    record.cell,
                    record.temperature_sensor,
                ),
            )
            inserted += 1
    connection.commit()
    return inserted



def parse_logs(paths: Iterable[str]) -> Iterator[DecodedRecord]:
    for source_file, line in iter_log_lines(paths):
        record = decode_line(line)
        if record is not None:
            logging.debug("Decoded PID %s from %s", hex(record.pid), Path(source_file).name)
            yield record



def main() -> None:
    parser = argparse.ArgumentParser(description="Decode OBD-II vehicle logs and load them into MySQL.")
    parser.add_argument(
        "--input",
        nargs="+",
        default=["sample_logs/*.log"],
        help="One or more glob patterns for log files (default: sample_logs/*.log)",
    )
    parser.add_argument("--dry-run", action="store_true", help="Decode records without inserting into MySQL")
    parser.add_argument("--verbose", action="store_true", help="Enable debug logging")
    args = parser.parse_args()

    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO, format="%(levelname)s: %(message)s")

    records = list(parse_logs(args.input))
    logging.info("Decoded %s matching records.", len(records))

    if args.dry_run:
        for record in records[:10]:
            logging.info(record)
        return

    connection = get_db_connection()
    try:
        ensure_table(connection)
        inserted = insert_records(connection, records)
        logging.info("Inserted %s records into the database.", inserted)
    finally:
        connection.close()


if __name__ == "__main__":
    main()

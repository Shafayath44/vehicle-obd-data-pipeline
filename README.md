# Vehicle OBD-II Data Pipeline and Visualization

This project decodes raw vehicle diagnostic log files, extracts battery-related measurements, stores the processed values in MySQL, and prepares the data for visualization in Grafana.

## What the project does

The pipeline reads `.log` files containing raw OBD-II response frames, identifies supported battery cell voltage and temperature sensor PIDs, converts the raw bytes into engineering values, and writes the structured results into a MySQL table.

## Architecture

```text
Vehicle OBD-II log files
        ↓
Python log parser and PID decoder
        ↓
MySQL database
        ↓
Grafana dashboard
```

## Features

- Parses raw OBD-II log files
- Extracts timestamps and PID payload bytes
- Decodes battery cell voltages to millivolts
- Decodes temperature sensor values to degrees Celsius
- Stores structured measurements in MySQL
- Supports Grafana-based visualization from the database layer

## Project structure

```text
vehicle-obd-data-pipeline/
├── parse_logs.py
├── database.py
├── requirements.txt
├── .env.example
├── .gitignore
├── sample_logs/
│   └── sample_vehicle.log
└── README.md
```

## Database schema

The parser writes decoded values into a table called `data` with the following fields:

- `time` – timestamp from the log line
- `value` – decoded measurement value
- `unit` – `mV` or `°C`
- `cell` – battery cell number for voltage entries
- `temperaturgeber` – temperature sensor number for temperature entries

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure database credentials

Copy `.env.example` into your own environment configuration or set the variables manually:

```bash
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_password_here
MYSQL_DATABASE=battery_data2
```

### 3. Create the database and table

```bash
python database.py
```

### 4. Parse log files and insert data

```bash
python parse_logs.py --input "sample_logs/*.log"
```

You can also run a dry test without inserting into MySQL:

```bash
python parse_logs.py --dry-run --input "sample_logs/*.log"
```

## Example decoding logic

- Battery cell voltage PIDs: `0x1E40` to `0x1EA5`
- Temperature sensor PIDs: `0x1EAE` to `0x1EBD`, plus `0x7425`
- Voltage conversion: `((a << 8) + b) / 4096 * 1000`
- Temperature conversion: `-(((a << 8) + b) / 64)`

## Notes for GitHub

This cleaned version removes hardcoded passwords from the original university project and replaces them with environment variables, so it is safe to publish.

## Suggested CV description

- Built a Python-based telemetry pipeline to decode raw OBD-II vehicle diagnostic logs and extract voltage and temperature-related measurements.
- Processed diagnostic records and stored structured values in a MySQL database for analysis.
- Prepared the stored data for Grafana-based visualization and monitoring dashboards.
- Developed an end-to-end workflow from raw vehicle logs to database-backed analytics.

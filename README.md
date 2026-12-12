# Mini Desk Fan Production Line

A Python simulation of a mini desk fan assembly line, developed for the Advanced Programming final project at SRH University.

Author: Abhijith Sajeendra Babu  
Student ID: 100008146

## Project overview

The system simulates fan assembly, product inspection, rejection, and packaging. A Tkinter HMI provides operator controls and displays production progress.

Production events and simulated inspection measurements are stored in InfluxDB. Grafana displays motor speed, temperature, and vibration.

## Production stages

1. Assemble the base and stand.
2. Install the motor.
3. Fit the blades and protective guard.
4. Connect the switch and power cable.
5. Inspect the assembled fan.
6. Package accepted fans.

Assembly defects are simulated using probabilities. Inspection checks use these demonstration limits:

| Measurement | Acceptance limit |
|---|---|
| Motor speed | 1700–2300 RPM |
| Temperature | 0–50 °C |
| Vibration | At most 1.8 mm/s |

Rejected fans are recorded with a defect reason.

All measurements and defects are simulated. The system does not control physical equipment or use AI image inspection.

## Requirements

- Windows with Python 3.11, including Tkinter
- Docker Desktop with the Linux container engine running
- A web browser
- Internet access for the initial package and Docker image downloads

## Initial setup

Open a terminal in the project folder.

Create a Python environment:

```powershell
py -3.11 -m venv .venv
```

Install the dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Copy the example settings:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and replace every placeholder with your own password or token. Use a long random token for `INFLUX_TOKEN`.

The `.env` file contains local credentials and must not be committed to Git.

Start InfluxDB and Grafana:

```powershell
docker compose up -d
```

Check the containers:

```powershell
docker compose ps
```

The initialization settings create the accounts and bucket on the first startup with empty volumes. Editing `.env` afterward does not automatically change existing account passwords or tokens.

## Start the HMI

```powershell
.\.venv\Scripts\python.exe hmi.py
```

- **Start:** Begin or resume production.
- **Stop:** Pause production while retaining the current fan.
- **Simulate conveyor jam:** Stop production and display a machine fault.
- **Reset:** Clear the fault, current fan, counters, and on-screen log. Production remains stopped until Start is pressed.

Reset does not delete records already stored in InfluxDB.

To run the terminal demonstration instead:

```powershell
.\.venv\Scripts\python.exe production.py
```

The demonstration processes ten fans. It does not write to InfluxDB.

## Database and dashboard

### InfluxDB

Open http://localhost:8087.

- Username: `admin`
- Password: The `INFLUX_PASSWORD` value in `.env`
- Organization: `fan-project`
- Bucket: `fan-production`
- Measurement: `fan_production`

The HMI records production-stage events, counters, rejection reasons, and inspection readings. Inspection measurements are recorded once per tested fan.

### Grafana

Open http://localhost:3001.

- Username: `admin`
- Password: The `GRAFANA_PASSWORD` value in `.env`

Add an InfluxDB data source with these settings:

| Setting | Value |
|---|---|
| Name | Fan InfluxDB |
| Query language | Flux |
| URL | http://influxdb:8086 |
| Organization | fan-project |
| Token | INFLUX_TOKEN from .env |
| Default bucket | fan-production |

Leave Basic authentication disabled, then select Save & test.

Import `grafana/fan-production-dashboard.json` through Grafana's dashboard import option. If the imported panels cannot find their data source, edit each panel and select the new Fan InfluxDB data source.

The dashboard contains motor speed, temperature, and vibration panels. Use Last 15 minutes and a 5-second refresh while the HMI is producing fans.

## Stop and resume

Close the HMI before stopping the database services. Closing the HMI allows pending database writes to finish.

Stop the containers from the project folder:

```powershell
docker compose stop
```

Resume them later:

```powershell
docker compose up -d
```

Docker volumes preserve InfluxDB records and saved Grafana dashboards across container restarts. Deleting the volumes deletes that stored information.

The exported dashboard JSON backs up the dashboard configuration, not the measurement data.

## Project files

| File | Purpose |
|---|---|
| production.py | Production stages, inspection, counters, and faults |
| hmi.py | Tkinter operator interface |
| database.py | Background writes to InfluxDB |
| docker-compose.yml | InfluxDB and Grafana services |
| requirements.txt | Python dependencies |
| .env.example | Credential placeholders |
| grafana/fan-production-dashboard.json | Exported dashboard configuration |

## Current limitations

- One fan is processed at a time.
- Measurements and defect probabilities are demonstration values.
- The conveyor jam is triggered manually for testing.
- Reset clears the active session.
- Machine-fault log entries are currently displayed in the HMI but are not stored in InfluxDB.
- Failed database writes are reported in the terminal; there is no durable offline queue.
- The HMI's in-memory production history grows during a session.

## AI assistance

AI assistance was used to develop and explain parts of the code. The accompanying project report documents the prompts, changes, testing, and limitations.

## Technical references

- Python Tkinter: https://docs.python.org/3/library/tkinter.html
- InfluxDB Docker setup: https://docs.influxdata.com/influxdb/v2/install/use-docker-compose/
- Grafana Docker setup: https://grafana.com/docs/grafana/latest/setup-grafana/installation/docker/
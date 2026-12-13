# Mini Desk Fan Production Line

A Python simulation of a mini desk fan assembly line, developed for the Advanced Programming final project at SRH University.

Author: Abhijith Sajeendra Babu  
Student ID: 100008146

## Project overview

The system simulates fan assembly, product inspection, rejection, and packaging. A Tkinter HMI provides operator controls and displays production progress.

Production events and simulated inspection measurements are stored in InfluxDB. Grafana displays motor speed, temperature, and vibration. A basic Computerized Maintenance Management System (CMMS) stores conveyor-jam maintenance records in a local SQLite database. A trained Random Forest model provides manual image inspection for synthetic fan drawings.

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

All measurements and defects are simulated. The system does not control physical equipment. AI image inspection is a separate manual demonstration using synthetic drawings; it does not determine the production simulation's pass/reject decisions.

## Requirements

- Windows with Python 3.11, including Tkinter
- Docker Desktop with the Linux container engine running
- A web browser
- Internet access for the initial package and Docker image downloads

SQLite is included with Python. The AI model trains locally on the CPU and does not require a GPU, an external AI service, or an API key.

## Initial setup

Open a terminal in the project folder. Run all commands below from that folder.

Create a Python environment:

```powershell
py -3.11 -m venv .venv
```

Install the dependencies, including the AI packages:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Copy the example settings:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and replace every placeholder with your own password or token. Use a long random token for `INFLUX_TOKEN`. Copy the example only when creating a new `.env` file; keep your existing credentials when updating this project.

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

For image inspection, complete the AI setup below before using **Inspect Image**. Production and CMMS can be used without a trained AI model.

## Start the HMI

```powershell
.\.venv\Scripts\python.exe hmi.py
```

- **Start:** Begin or resume production.
- **Stop:** Pause production while retaining the current fan.
- **Simulate conveyor jam:** Stop production, display a machine fault, record the event in InfluxDB, and create an Open maintenance record.
- **Reset:** Clear the fault, current fan, counters, and on-screen log. Production remains stopped until Start is pressed.
- **Maintenance:** View and complete stored maintenance records.
- **Inspect Image:** Select a synthetic fan drawing and display the AI prediction.

Reset does not delete records already stored in InfluxDB or the local maintenance database.

To run the terminal demonstration instead:

```powershell
.\.venv\Scripts\python.exe production.py
```

The demonstration processes ten fans. It does not write to InfluxDB or create CMMS records.

## CMMS: maintenance records

The HMI automatically creates `cmms.db` in the project folder when it starts. This SQLite database stores maintenance records separately from the InfluxDB production and machine-event data.

To demonstrate the maintenance workflow:

1. Start production in the HMI.
2. Click **Simulate conveyor jam**. Production stops and displays **FAULT: Conveyor jam — press Reset**. An **Open** record is created for the Conveyor.
3. Click **Maintenance** to view the record. The table shows its ID, creation time, machine, reason, status, completion time, and repair notes. All maintenance timestamps are in UTC.
4. Select the Open record and click **Complete selected record**.
5. Enter repair notes describing the simulated maintenance, for example: "Removed the simulated conveyor obstruction and checked the belt."
6. Confirm the notes. The record changes to **Completed** and receives a completion timestamp. Use **Refresh** to reload the records when needed.
7. Close the maintenance window, click **Reset**, then **Start** to resume production.

Repair notes are required to complete a record. Completing a maintenance record does not clear the HMI fault or restart production. Reset can clear the fault independently; this demonstration does not enforce maintenance completion before restarting.

Maintenance records remain available after closing and restarting the HMI. Reset does not remove them. The local `cmms.db` file is excluded from Git, so a fresh clone starts with an empty maintenance database. To back up existing maintenance records, close the HMI and copy `cmms.db` to a separate backup location. Keep the local database if you want to retain your maintenance history.

## AI: synthetic fan image inspection

The AI feature classifies front-view synthetic fan drawings into three classes:

| Class | Meaning |
|---|---|
| normal | All three blades and the protective guard are drawn |
| missing_blade | One blade is absent |
| missing_guard | The protective guard is absent |

### Generate the training and test images

After installing the requirements, run:

```powershell
.\.venv\Scripts\python.exe -m ai.generate_data
```

This creates 900 training images (300 per class) and 270 test images (90 per class) under `ai/data/`. Training and test splits use separate fixed random seeds. These images are generated drawings, not real fan photographs.

### Train and evaluate the model

```powershell
.\.venv\Scripts\python.exe -m ai.train
```

The script trains a Random Forest with 250 trees using the training split, checks for identical files shared between the splits, and evaluates the model on the separate test split. It saves:

- `ai/models/fan_classifier.joblib`: the locally trained model and its metadata.
- `ai/reports/test_metrics.json`: sample counts, accuracy, per-class results, confusion matrix, and package versions.
- `ai/reports/confusion_matrix.csv`: actual classes versus predicted classes.
- `ai/reports/test_predictions.csv`: the prediction for each test image.

The committed evaluation reports record **265 correct predictions out of 270 test images (98.1% accuracy)**. Five normal drawings were classified as missing a blade. This result applies to this synthetic dataset; training and test images use the same drawing generator and do not demonstrate accuracy on real photographs. Model scores shown during inspection are not guarantees of correctness.

Generated images in `ai/data/` and the trained model in `ai/models/` are excluded from Git. After cloning the repository, run image generation and training to recreate them. Training again replaces the local model and evaluation reports. Restart the HMI after retraining so it loads the new model.

### Inspect an image in the HMI

1. Start the HMI and click **Inspect Image**.
2. Choose a sample such as `ai/data/test/normal/0000.png`, `ai/data/test/missing_blade/0000.png`, or `ai/data/test/missing_guard/0000.png`.
3. Review the image preview, predicted class, model score, and scores for all three classes.
4. Close the result window when finished. Inspection runs in a background worker so the HMI remains responsive.

Manual image inspection does not change completed/rejected counts, create maintenance records, or write AI results to InfluxDB.

To inspect a drawing from the terminal instead:

```powershell
.\.venv\Scripts\python.exe -m ai.inspect_image ai/data/test/normal/0000.png
```

If inspection reports **No trained model found**, generate the images and run training. If an AI package is missing, install `requirements.txt` using the project's virtual-environment Python as shown above. Only load the model generated locally by this project's training script.

## Database and dashboard

### InfluxDB

Open http://localhost:8087.

- Username: `admin`
- Password: The `INFLUX_PASSWORD` value in `.env`
- Organization: `fan-project`
- Bucket: `fan-production`
- Production measurement: `fan_production`
- Machine-event measurement: `fan_machine_events`

The HMI records production-stage events, counters, rejection reasons, and inspection readings. Inspection measurements are recorded once per tested fan. Conveyor jams are recorded separately as machine events.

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

Import `grafana/fan-production-dashboard.json` through Grafana's dashboard import option. The JSON references the original data source ID. On a fresh Grafana installation, edit all seven imported panels, select your new **Fan InfluxDB** data source, apply each panel change, and save the dashboard.

The dashboard includes four summary panels for completed fans, rejected fans, rejection rate, and conveyor jam count, plus three graphs for motor speed, temperature, and vibration. Its saved time range is **Last 24 hours**, with a **5-second refresh**. Use **Last 15 minutes** for a shorter live demonstration.

Summary panels count stored events within the selected time range, including events from before an HMI Reset or restart. Rejection rate is rejected fans divided by completed plus rejected fans, multiplied by 100. It displays zero when that time range contains no completed or rejected fans.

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

Docker volumes preserve InfluxDB records and saved Grafana dashboards across container restarts. Deleting the volumes deletes that stored information. Maintenance records persist separately in the project's `cmms.db` file.

The exported dashboard JSON backs up the dashboard configuration, not the measurement data or maintenance database.

## Project files

| File or folder | Purpose |
|---|---|
| production.py | Production stages, inspection, counters, and faults |
| hmi.py | Tkinter operator interface and manual AI inspection |
| database.py | Background writes to InfluxDB |
| cmms.py | SQLite maintenance storage and record viewer |
| cmms.db | Local maintenance history; created automatically and excluded from Git |
| ai/generate_data.py | Reproducible synthetic training and test images |
| ai/train.py | Random Forest training and evaluation |
| ai/inspect_image.py | Shared image preprocessing and model inference |
| ai/reports/ | Saved evaluation metrics, confusion matrix, and predictions |
| ai/data/ | Generated images; excluded from Git |
| ai/models/ | Locally trained model; excluded from Git |
| evidence/ | Screenshots of production, faults, CMMS, Grafana, and AI results |
| docker-compose.yml | InfluxDB and Grafana services |
| requirements.txt | Python dependencies |
| .env.example | Credential placeholders |
| grafana/fan-production-dashboard.json | Exported dashboard configuration |

## Current limitations

- One fan is processed at a time.
- Measurements and defect probabilities are demonstration values.
- The conveyor jam is triggered manually for testing.
- Reset clears production progress, counters, and the on-screen log. The InfluxDB session ID remains unchanged until the HMI restarts.
- CMMS is a basic local record workflow, without scheduling, user roles, or a maintenance-completion restart interlock.
- AI is a manual classifier for synthetic drawings and has not been validated on real photographs. Its results do not affect production decisions.
- Failed InfluxDB writes are reported in the terminal; there is no durable offline queue.
- The HMI's in-memory production history grows during a session.

## AI assistance

AI assistance was used to develop and explain parts of the code. The accompanying project report documents the prompts, changes, testing, and limitations. This development assistance is separate from the locally trained image classifier described above.

## Technical references

- Python Tkinter: https://docs.python.org/3/library/tkinter.html
- Python SQLite: https://docs.python.org/3/library/sqlite3.html
- InfluxDB Docker setup: https://docs.influxdata.com/influxdb/v2/install/use-docker-compose/
- Grafana Docker setup: https://grafana.com/docs/grafana/latest/setup-grafana/installation/docker/
- scikit-learn Random Forest: https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestClassifier.html

# Fresh setup verification

On 12 December 2026, a fresh GitHub clone of commit e3e42cfa40af1e60f4375edb37edfac108e6a36b was tested on Windows with Python 3.11.9 and Docker Desktop. The checks followed the README using a new virtual environment, newly generated credentials, empty InfluxDB and Grafana volumes, and a new local CMMS database.

| Check | Result |
| --- | --- |
| Python environment | The README command created a new virtual environment. All six pinned requirements installed successfully, and pip check reported no broken requirements. |
| AI image generation | The generation command created 900 training images and 270 test images. |
| AI training | The training command produced a local model and reproduced 265 correct predictions out of 270 test images, with the same confusion matrix as the committed evaluation. |
| AI inference | The terminal classified the normal sample as normal with a 68.4% score. HMI inspection displayed the missing blade sample with an 83.6% score while production continued. |
| Initial Docker setup | Empty test volumes initialized the admin accounts, fan-project organization, and fan-production bucket. InfluxDB and Grafana health checks passed. |
| HMI workflow | The fresh HMI opened with zero counters. Start produced fans, inspection readings and a rejection. A simulated jam stopped production. Reset cleared the fault and counters, Start resumed production, and Stop paused it. |
| Production storage | After closing the test HMI, InfluxDB contained 57 production-stage events and one Conveyor jam event. |
| CMMS | The jam created Open record 1. Completing it saved repair notes and a UTC completion timestamp. A separate process retrieved that Completed record after the HMI had closed. |
| Grafana setup | The new data source health test succeeded. The dashboard was imported after selecting the new data source for all seven panels, as described in the README. Configuration and panel checks used Grafana's local HTTP API. |
| Dashboard queries | All seven panel queries returned data without an error. Summary values were 8 completed, 2 rejected, 20% rejection rate and 1 conveyor jam. Each inspection graph returned nine measurements. |
| Container restart | Restarting the test containers preserved the same 57 production events, jam event, data source, dashboard and panel query results. |

The dashboard totals include the production events from both sides of the HMI Reset. The synthetic AI evaluation covers drawings made by the project's generator. This test ran on the existing Windows computer with already installed Python, Docker Desktop and cached Docker images. It did not test installation of those prerequisites on another computer or a first Docker image download.

The test used Compose project mini-desk-fan-setup-test to keep its volumes separate. The original project containers were temporarily stopped to free the README's ports, then restored. Test containers and test Docker volumes were removed after verification. The separate local clone retains the generated model, images and CMMS record for review.

The README dashboard instructions were clarified to require data source selection for all seven panels on a fresh installation and to describe the saved 24-hour time range and four summary panels.

# InfluxDB outage test

On 12 December 2026, the production HMI stayed responsive through a 3 minute 11 second InfluxDB outage. The same HMI session resumed writing production events after the database restarted. Only the project's InfluxDB container was stopped. Grafana stayed running throughout.

| Check | Observation |
| --- | --- |
| Before the outage | InfluxDB stored the motor installation event for fan 448 at 09:56:45.360584192 UTC. |
| During the outage | Docker recorded the container stop at 09:57:02.350 UTC. The HMI continued processing fans and responded to Stop and Start. The terminal reported failed writes to port 8087 with Windows connection error 10061. |
| After the restart | Docker recorded the restart at 10:00:13.526 UTC. By 10:02:04.803 UTC the health check passed. A query returned the electrical assembly event for fan 519 at 10:02:04.143994624 UTC with the same session ID as fan 448. |
| Existing data | A separate query after recovery retrieved the original fan 448 event by timestamp and session. |
| Dashboard | Grafana displayed all seven panels again. Its 15-minute window showed 91 completed fans, 19 rejected fans, a 17.3% rejection rate and zero conveyor jams. |

**Scope of the result.** The test verified operator control during the outage, retention of the checked pre-outage event, and recovery of new writes. The writer has limited retries and no durable offline queue. The test did not count how many events generated during the outage ultimately reached InfluxDB.

## Screenshots

The HMI image is cropped to the production data and does not include the top controls. Stop/Start responsiveness was observed during the live test described above; the still image alone does not demonstrate that interaction.

1. The HMI shows fan 461 at the blade and guard stage after Stop and Start, with 382 completed and 78 rejected. [HMI during the outage](database-outage-hmi-responsive.png)
2. The terminal shows the failed write and refused connection to InfluxDB. [Database write errors](database-outage-write-errors.png)
3. The replacement screenshot shows all seven panels queried again for the original recovery window (09:49:19.933–10:04:19.933 UTC). This later query returned 92 completed fans, 19 rejected fans, a 17.1% rejection rate and zero jams. The Dashboard row above records the counts visible during the live test. [Recovered Grafana dashboard](database-outage-grafana-recovered.png)

# Incident and recovery exercise
1. Run the local service or Compose; open the dashboard and run probes.
2. In Compose, run `docker compose stop app` and inspect Prometheus Targets. Alert state becomes pending and then firing after 30 seconds plus scrape/evaluation delays. Restart with `docker compose start app`. Confirm targets recover and run `python ops/smoke.py`. This intentionally interrupts only your own lab.
3. For Kubernetes, use the local kind cluster `kind-zellijops` and run `bash ops/rollback-lab.sh`: a deliberately nonexistent local image should make a release upgrade fail; the prior deployment is restored. The script refuses other contexts.
4. Save the output of the commands, record incident start/recovery time, and write a short root cause and prevention note. Do not present simulated incidents as real production incidents.

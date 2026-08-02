# Spendly Monitoring

Prometheus + Grafana monitoring stack for the Spendly expense tracker.

This stack scrapes the Flask app's `/metrics` endpoint (exposed by
`prometheus-flask-exporter`), stores the time series in Prometheus, and renders
them in pre-provisioned Grafana dashboards with a set of alerting rules.

## Layout

```
monitoring/
├── prometheus.yml                        # Prometheus config (scrape jobs, rules)
├── alerts.yml                            # Alerting rules (error rate, latency, uptime)
├── docker-compose.monitoring.yml         # Prometheus + Grafana containers
├── README.md                             # This file
└── grafana/
    ├── provisioning/
    │   ├── datasources/prometheus.yml    # Auto-wired Prometheus datasource
    │   └── dashboards/dashboards.yml     # Auto-wired dashboard provider
    └── dashboards/spendly.json           # Spendly dashboard (7 panels)
```

## Prerequisites

- Docker and Docker Compose (v2+ recommended).
- The Spendly Flask app running **with Prometheus enabled** (see below) and
  reachable at `web:5001` from the Prometheus container.

## Enable Prometheus in the Flask app

Prometheus support is opt-in via the `PROMETHEUS_ENABLED` config flag
(`config.py`, default `false`). When enabled, `app.py` registers
`PrometheusMetrics(app)`, which exposes the `/metrics` endpoint.

Set it in your `.env` (copy from `.env.example` if you have not):

```dotenv
PROMETHEUS_ENABLED=true
```

Or export it inline:

```bash
PROMETHEUS_ENABLED=true flask --app app run --port 5001
```

Verify the endpoint is live:

```bash
curl http://localhost:5001/metrics | head -n 20
```

You should see metrics such as `flask_http_request_total`,
`flask_http_request_duration_seconds_bucket`, and `process_resident_memory_bytes`.

### Important: port alignment

Prometheus scrapes the app at `web:5001` (see `prometheus.yml`). This matches
the app's default `PORT` in `config.py` (5001). Note that the production
`Dockerfile` hard-codes `gunicorn --bind 0.0.0.0:5000`, so when running the app
in a container you must make it listen on **5001** for the scrape target to
work:

```yaml
# docker-compose.yml -> web service
environment:
  PORT: 5001        # override the Dockerfile's 5000
# and the matching port mapping
ports:
  - "${APP_PORT:-5001}:5001"
```

Alternatively, edit `targets` in `monitoring/prometheus.yml` to match the port
your app actually listens on (e.g. `['web:5000']`).

## Start the monitoring stack

```bash
cd monitoring
docker compose -f docker-compose.monitoring.yml up -d
```

This starts:

- **Prometheus** on `http://localhost:9090`
- **Grafana** on `http://localhost:3000`

The Prometheus data (30-day retention) and Grafana data persist in named
volumes (`prometheus_data`, `grafana_data`).

To stop:

```bash
docker compose -f docker-compose.monitoring.yml down
```

To stop and wipe stored metrics:

```bash
docker compose -f docker-compose.monitoring.yml down -v
```

### Networking: reaching the `web` service

The monitoring stack defines its own `monitoring` bridge network. For
Prometheus to resolve the `web` hostname, the app container must be on a
network Prometheus can reach. If the app is running from the root
`docker-compose.yml` (which uses the `spendly-network`), attach the monitoring
services to that network as well:

```yaml
# monitoring/docker-compose.monitoring.yml
services:
  prometheus:
    networks:
      - monitoring
      - spendly-network   # add this

networks:
  spendly-network:
    external: true        # add this
```

Or run the app with the monitoring compose file together:

```bash
docker compose -f docker-compose.yml -f monitoring/docker-compose.monitoring.yml up -d
```

(If both files are used, add the `spendly-network` override above so Prometheus
and Grafana join the app network.)

## Access the dashboards

1. Open Grafana: <http://localhost:3000>
2. Log in with the default credentials (see below).
3. Go to **Dashboards** -> **Spendly - Application Monitoring** (it is
   auto-provisioned from `monitoring/grafana/dashboards/spendly.json`).

Panels included:

| Panel                     | Type       | Query |
| ------------------------- | ---------- | ----- |
| Request Rate by Status    | time series | `sum by (status) (rate(flask_http_request_total[5m]))` |
| Response Time P95         | time series | `histogram_quantile(0.95, sum(rate(flask_http_request_duration_seconds_bucket[5m])) by (le))` |
| Response Time P50         | time series | same with `0.50` quantile |
| Error Rate (5xx)          | stat       | `100 * sum(rate(flask_http_request_total{status=~"5.."}[5m])) / sum(rate(flask_http_request_total[5m]))` |
| Total Requests (24h)      | stat       | `sum(increase(flask_http_request_total[24h]))` |
| Memory Usage (RSS)        | gauge      | `process_resident_memory_bytes` |
| Active Endpoints           | table      | `sum by (path) (increase(flask_http_request_total[1h]))` |

Prometheus UI: <http://localhost:9090> — run ad-hoc queries, inspect targets
(**Status** -> **Targets**), and view firing alerts (**Alerts**).

## Default Grafana credentials

| Field      | Value             |
| ---------- | ----------------- |
| Username   | `admin`           |
| Password   | `spendly-grafana` |

These come from `GF_SECURITY_ADMIN_USER` / `GF_SECURITY_ADMIN_PASSWORD` in
`monitoring/docker-compose.monitoring.yml`. **Change the password after first
login**, and keep it out of version control if you deploy this stack.

Sign-ups are disabled (`GF_USERS_ALLOW_SIGN_UP=false`).

## Alerts

Alert rules live in `monitoring/alerts.yml` and are loaded by Prometheus via
`rule_files` in `prometheus.yml`:

| Alert            | Severity | Expression | Fires when |
| ---------------- | -------- | ---------- | ---------- |
| `HighErrorRate`  | critical | `rate(flask_http_request_total{status=~"5.."}[5m]) > 0.05` | >0.05 5xx responses/sec sustained for 5m |
| `SlowResponses`  | warning  | `histogram_quantile(0.95, rate(flask_http_request_duration_seconds_bucket[5m])) > 2` | p95 latency >2s sustained for 5m |
| `AppDown`        | critical | `up{job="spendly"} == 0` | scrape target down for 1m |

### Configuring alerts

- **Edit thresholds**: adjust the `expr` / `for` values in `monitoring/alerts.yml`,
  then reload Prometheus:
  ```bash
  curl -X POST http://localhost:9090/-/reload
  ```
  (or restart the Prometheus container).
- **See active alerts**: Prometheus UI -> **Alerts**, or
  `http://localhost:9090/alerts`.
- **Send notifications**: the `alerting` block in `prometheus.yml` is currently
  empty. Point it at an Alertmanager (or your preferred receiver) to deliver
  alerts to Slack/email/...:
  ```yaml
  alerting:
    alertmanagers:
      - static_configs:
          - targets: ['alertmanager:9093']
  ```
- **Visualize alerts in Grafana**: the `Spendly` dashboard's **Annotations &
  Alerts** source will show firing alert state on graphs once alerts are
  active.

## Troubleshooting

- **No data in Grafana**: confirm the app is scraping — Prometheus UI ->
  **Status** -> **Targets** should show `spendly` as **UP**. Check that the app
  is on a network Prometheus can reach (see *Networking* above) and that the
  port in `prometheus.yml` matches the app's listen port.
- **`flask_http_request_total` missing**: metrics are only exported when
  `PROMETHEUS_ENABLED=true` at app startup.
- **`web:5001` does not resolve**: the Prometheus container cannot reach the
  app container. Fix the shared network (see *Networking* above) rather than
  using `localhost` (Prometheus and the app run in separate containers).
- **Port 3000/9090 already in use**: change the host-side mapping in
  `monitoring/docker-compose.monitoring.yml` (e.g. `"3001:3000"`).

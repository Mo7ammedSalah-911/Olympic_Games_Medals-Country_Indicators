# Scheduled Pipeline Runs

Run the offline pipeline once per week. Endpoint, timeout, delay, retry count, and backoff settings come from `config.yaml`; scheduled offline runs do not contact external services.

When a download is required, the API retries up to the configured five attempts. Between attempts it waits `backoff_factor * 2^(attempt - 2)` seconds; after the final failed attempt the error is surfaced and the run stops.

## Windows Task Scheduler

```powershell
python -m src.pipeline --offline
```

Use the project root as the working directory, run weekly, and on failure retry five times.

## Cron

```cron
0 9 * * 1 cd /path/to/project7 && python -m src.pipeline --offline
```

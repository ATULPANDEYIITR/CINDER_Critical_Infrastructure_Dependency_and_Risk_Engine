# Deployment guide

## Local development

Install Python 3.11 or later, create a virtual environment, install requirements-dev.txt and run python main.py. The development server binds to loopback by default.

## Local container

From the repository root, run docker compose up --build. The service is available at http://127.0.0.1:8000.

The Compose profile binds only to loopback, runs as UID 10001, drops all Linux capabilities, sets no-new-privileges, and uses a read-only container root with temporary scratch space. Its health check uses /api/ready, which verifies the dashboard assets and in-memory demonstration snapshot.

Useful commands: docker compose logs -f cinder, docker compose ps and docker compose down.

## Environment

- CINDER_HOST: bind address. Container deployments use 0.0.0.0 inside the container; keep the host port loopback-bound unless approved ingress is configured.
- CINDER_PORT: application port, default 8000.
- LOG_LEVEL: Uvicorn logging threshold.\n- CINDER_MAX_REQUEST_BODY_BYTES: maximum accepted POST/PUT/PATCH body size in bytes; defaults to 1048576 (1 MiB).

The process environment is authoritative. The application does not load .env files automatically.

## Production deployment checklist

The repository has no live deployment target or credentials. Before deployment to a shared or public environment, complete the security controls in SECURITY.md, add authentication and authorisation, persistence, audit, backups, monitoring, TLS ingress, secrets management and an approved infrastructure data adapter. Configure health checks, resource requests/limits, graceful shutdown and a documented rollback plan.

Do not publish the synthetic application as an operational source of truth. No production URL is configured by this repository.


## Request limits and process metrics

The application rejects mutating request bodies larger than CINDER_MAX_REQUEST_BODY_BYTES with HTTP 413. The default is 1 MiB. Responses include X-Request-ID so an operator can correlate an HTTP response with the corresponding application log entry. Clients may supply a short alphanumeric/dot/underscore/hyphen request ID; malformed values are replaced.

GET /api/metrics returns process-local request totals, status counts, uptime and latency summaries. These values reset on restart and are not aggregated across workers. Export them to a centrally managed monitoring system before a multi-worker or shared deployment. /api/health is a liveness check; /api/ready verifies the local assets and demo snapshot required to serve the application.

The default host binding remains loopback. Changing CINDER_HOST or publishing the port beyond loopback does not add authentication or TLS.

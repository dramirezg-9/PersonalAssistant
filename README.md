# Personal Assistant

A microservice application that monitors your inbox and takes automated actions on emails using a local LLM. Designed to extend to calendar and social media over time.

## Prerequisites

- Docker + Docker Compose
- [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/install-guide.html) (required for GPU acceleration)
- An IMAP-enabled email account (or Proton Mail via Proton Bridge)

Verify Docker can see your GPU before starting:

```bash
docker run --rm --gpus all nvidia/cuda:12.3.0-devel-ubuntu22.04 nvidia-smi
```

## Setup

1. Clone the repo and copy the environment file:

```bash
cp .env.example .env
```

2. Fill in your credentials in `.env`:

```env
# IMAP
IMAP_HOST=127.0.0.1       # Proton Bridge listens here
IMAP_PORT=1143             # Proton Bridge STARTTLS port
IMAP_USER=you@proton.me
IMAP_PASSWORD=             # Bridge-specific password, not your Proton password
IMAP_STARTTLS=true

# MinIO (object storage for attachments)
MINIO_ROOT_USER=minioadmin
MINIO_ROOT_PASSWORD=minioadmin
MINIO_BUCKET=emails
```

> **Proton Bridge**: must be running on your host machine before starting the stack.
> The `imap_worker` uses `network_mode: host` to reach it at `127.0.0.1:1143`.

> **Other providers**: set `IMAP_STARTTLS=false`, `IMAP_PORT=993`, and use the provider's IMAP host.
> Gmail requires an [App Password](https://myaccount.google.com/apppasswords).

3. Fix SELinux permissions on Fedora (required before first run):

```bash
sudo chcon -Rt svirt_sandbox_file_t ./data/postgres ./data/redis ./data/ollama ./data/minio
```

4. Start all services:

```bash
docker compose up -d
```

On first run, `ollama-pull` will automatically download the `gemma4:e2b` model. The orchestrator will not start until the download completes. Subsequent starts use the cached model from `./data/ollama`.

## Services and ports

| Service | URL | Description |
|---|---|---|
| Frontend | http://localhost:3000 | React UI |
| Backend API | http://localhost:8000 | FastAPI — Swagger at `/docs` |
| MinIO Console | http://localhost:9001 | Attachment browser (user/pass from `.env`) |
| PostgreSQL | localhost:5432 | Database |
| Redis | localhost:6379 | Queue |
| Ollama | http://localhost:11434 | Local LLM inference |

## Using the app

### Emails page (`/`)
Lists all emails synced from your inbox, with their classification result once processed.

### Processes page (`/processes`)
Toggle orchestrator processes on or off at runtime. Changes take effect on the next email processed — no restart needed.

| Process | What it does |
|---|---|
| `email_classification` | Asks the LLM to classify each email as `reply`, `archive`, `flag`, or `ignore`. If off, `classification` is left null. |

## API endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/api/v1/emails/` | List all emails |
| GET | `/api/v1/emails/{id}` | Get a single email |
| GET | `/api/v1/emails/{id}/attachments` | List attachments for an email |
| GET | `/api/v1/attachments/{id}/download` | Download attachment (presigned MinIO URL) |
| GET | `/api/v1/processes/` | List all processes and their state |
| PATCH | `/api/v1/processes/{name}` | Toggle a process on or off |

## Inspecting the Redis queue

```bash
# Queue depth
docker compose exec redis redis-cli LLEN queue:emails

# Peek at first 10 UUIDs
docker compose exec redis redis-cli LRANGE queue:emails 0 9
```

## Database migrations

Migrations run automatically on backend startup. To run or generate manually:

```bash
docker compose exec backend alembic upgrade head
docker compose exec backend alembic revision --autogenerate -m "describe your change"
```

## Utility scripts

```bash
# Mark all inbox messages as unseen (triggers re-ingestion on next poll)
python3 scripts/mark_all_unseen.py

# Mark all inbox messages as seen (stop re-ingesting old mail)
# Edit the script and change '-FLAGS' to '+FLAGS'
```

## Persistent data

All data lives under `./data/` (git-ignored):

```
data/
├── postgres/   # PostgreSQL
├── redis/      # Redis snapshots
├── ollama/     # LLM models
└── minio/      # Email attachments
```

To reset everything:

```bash
docker compose down
rm -rf data/
```

## Stopping

```bash
docker compose down        # stop containers, keep data
docker compose down -v     # stop and remove named volumes (if any)
```

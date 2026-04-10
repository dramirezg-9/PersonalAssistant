# Project Skeleton

```
.
├── docker-compose.yml              # All 9 services (incl. ollama-pull init container)
├── .env.example                    # Environment variables template
├── .gitignore
├── README.md                       # Setup and usage guide
├── Plan.md                         # Architecture, goals, process registry
├── SKELETON.md                     # This file
│
├── scripts/
│   └── mark_all_unseen.py          # Marks all INBOX messages as unseen (reads from .env)
│
├── backend/                        # FastAPI service
│   ├── Dockerfile                  # Runs entrypoint.sh on start
│   ├── entrypoint.sh               # alembic upgrade head → uvicorn
│   ├── requirements.txt
│   ├── alembic.ini                 # Alembic config (URL injected from settings)
│   ├── alembic/
│   │   ├── env.py                  # Async engine, imports all models
│   │   ├── script.py.mako          # Migration template (includes pgvector import)
│   │   └── versions/
│   │       ├── 0001_create_emails_table.py                  # emails table + vector extension
│   │       ├── 0002_add_classification_and_processes.py     # classification col + processes table
│   │       └── 0003_create_email_attachments.py             # email_attachments table
│   └── app/
│       ├── main.py                 # App entrypoint
│       ├── core/
│       │   ├── config.py           # Pydantic settings (DATABASE_URL, REDIS_URL, MINIO_*)
│       │   └── database.py         # Async SQLAlchemy engine + session + Base
│       ├── models/
│       │   ├── email.py            # Email model (message_id, body, classification, embedding)
│       │   ├── process.py          # Process model (name, enabled)
│       │   └── attachment.py       # EmailAttachment model (email_id FK, object_key, bucket)
│       ├── schemas/
│       │   ├── email.py            # EmailRead, EmailCreate
│       │   ├── process.py          # ProcessRead, ProcessUpdate
│       │   └── attachment.py       # AttachmentRead
│       ├── services/               # Business logic (to be added)
│       └── api/
│           └── v1/
│               ├── __init__.py     # Router aggregator
│               └── endpoints/
│                   ├── emails.py       # GET /emails/, GET /emails/{id}
│                   ├── processes.py    # GET /processes/, PATCH /processes/{name}
│                   └── attachments.py  # GET /emails/{id}/attachments, GET /attachments/{id}/download
│
├── orchestrator/                   # LangGraph service
│   ├── Dockerfile
│   ├── requirements.txt
│   └── orchestrator/
│       ├── main.py                 # blpop UUID → fetch email → run graph → mark processed
│       ├── config.py               # Settings (DATABASE_URL, OLLAMA_URL, model, queue)
│       ├── graphs/
│       │   └── email_graph.py      # StateGraph: classify (checks process flag) → execute → END
│       ├── agents/                 # Future: specialized agents
│       └── tools/                  # Future: LangChain tools
│
├── imap_worker/                    # Email polling worker
│   ├── Dockerfile
│   ├── requirements.txt
│   └── worker/
│       ├── main.py                 # Poll loop (imaplib) → parse → INSERT to DB → upload to MinIO → rpush UUID
│       └── config.py               # Settings (IMAP_*, DATABASE_URL, REDIS_URL, MINIO_*, poll_interval)
│
├── frontend/                       # React + Vite + nginx
│   ├── Dockerfile                  # Multi-stage: vite build → nginx
│   ├── nginx.conf                  # SPA routing + /api proxy to backend
│   ├── vite.config.js
│   ├── package.json
│   └── src/
│       ├── main.jsx
│       ├── App.jsx                 # Router + nav (Emails, Processes)
│       ├── pages/
│       │   ├── EmailsPage.jsx      # Lists emails with classification result
│       │   └── ProcessesPage.jsx   # Toggle orchestrator processes on/off
│       ├── components/             # Shared UI components (to be added)
│       ├── hooks/                  # Custom React hooks (to be added)
│       └── services/               # API client functions (to be added)
│
└── data/                           # Persistent volumes (git-ignored, SELinux-labeled)
    ├── postgres/
    ├── redis/
    ├── ollama/                     # Downloaded models cached here
    └── minio/                      # Email attachments
```

## Data Flow

```
[IMAP Server]
     |  poll every 30s (imaplib, batches of 20)
     v
[IMAP Worker]
     |              |
  INSERT email    upload attachments
  (received_at     v
  from Date hdr) [MinIO]
     |
  rpush UUID
     v
[Redis queue:emails]
     |  blpop
     v
[LangGraph Orchestrator]
     |              |
  check process   invoke LLM
  flag in DB          v
     |            [Ollama]
     v           (Gemma4:e2b)
  UPDATE classification,
  SET processed = true
     |
     v
[FastAPI Backend]
     |
     v
[React Frontend (nginx)]
```

## Key Design Decisions

- **IMAP worker writes to DB first**, then pushes only the UUID to Redis. Emails are visible immediately, even if the orchestrator is down.
- **Attachments stored in MinIO** at `emails/{email_id}/{filename}`. DB records reference bucket + object key. Downloads via presigned URLs.
- **`received_at` from email `Date` header**, not ingestion time. Falls back to `utcnow()` if header is missing or malformed.
- **imaplib over aioimaplib** — Proton Bridge uses IMAP LITERAL+ (RFC 7888) which aioimaplib 1.1.0 can't parse. stdlib `imaplib` handles it correctly, run via `asyncio.to_thread`.
- **Batch polling (20/cycle)** — avoids blocking for long periods on large inboxes.
- **Orchestrator process flags** stored in the `processes` table, toggled live from the frontend. Unknown processes default to `off`.
- **Classification is nullable** — left as `null` when `email_classification` is off.
- **Alembic owns the schema** — `entrypoint.sh` runs `alembic upgrade head` before starting uvicorn.
- **Ollama model pre-pulled** by the `ollama-pull` init container; cached in `./data/ollama`.
- **SELinux (Fedora)** — all `./data/*` directories need `chcon -Rt svirt_sandbox_file_t` before first run.
- **imap_worker uses `network_mode: host`** to reach Proton Bridge on `127.0.0.1`.

## Getting Started

```bash
cp .env.example .env
# Fill in IMAP_* credentials
sudo chcon -Rt svirt_sandbox_file_t ./data/postgres ./data/redis ./data/ollama ./data/minio
docker compose up -d
```

See `README.md` for full setup instructions.

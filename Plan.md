# Personal Assistant — Project Plan

## Overview

A microservice application that takes automated actions based on email communications, with planned extensions to calendar and social media.

## Services

| Service | Technology | Role |
|---|---|---|
| Frontend | React + Vite + nginx | User interface |
| Backend | FastAPI | REST API and process config |
| Database | PostgreSQL 16 + pgvector | Persistent storage and vector search |
| Orchestrator | LangGraph | Agentic workflow orchestration |
| LLM | Ollama (Gemma4:e2b) | Local inference (GPU, 32K context) |
| IMAP Worker | Python + imaplib | Email polling → writes to DB + MinIO |
| Object Storage | MinIO | Attachment storage (S3-compatible) |
| Queue | Redis | UUID queue between IMAP worker and orchestrator |

## Goals

- [x] Define architecture
- [x] Scaffold project skeleton
- [x] Database versioning with Alembic
- [x] IMAP worker polls for emails, persists them to PostgreSQL
- [x] Attachments uploaded to MinIO, records stored in DB
- [x] Email `received_at` reflects the original `Date` header
- [x] IMAP worker pushes email UUID to Redis queue (not full payload)
- [x] LangGraph orchestrator classifies emails via Ollama
- [x] Orchestrator writes classification result back to DB
- [x] Backend exposes REST API for emails, attachments, and process config
- [x] Frontend displays emails
- [x] Frontend process config page — toggle orchestrator processes on/off at runtime
- [ ] Implement action handlers (reply, archive, flag) in orchestrator
- [ ] Add email embeddings via pgvector for semantic search/context
- [ ] Frontend: display attachments with download links
- [ ] Extend to calendar events
- [ ] Extend to social media

## Architecture

```
[IMAP Server (Proton Bridge)]
     |  poll every 30s
     v
[IMAP Worker]
     |              |
  INSERT email    upload attachments
     v              v
[PostgreSQL]     [MinIO]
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

## Process Registry

Orchestrator processes are toggled at runtime from the frontend (`/processes`).
If a process is not found in the DB, it defaults to **off**.

| Process name | What it does | Default |
|---|---|---|
| `email_classification` | Classifies each email as reply / archive / flag / ignore | off |

## Notes

- Proton Bridge uses IMAP LITERAL+ (RFC 7888) which is incompatible with aioimaplib — switched to stdlib `imaplib` running via `asyncio.to_thread`
- Polling runs in batches of 20 emails per cycle to avoid blocking on large inboxes
- Fedora + SELinux requires `chcon -Rt svirt_sandbox_file_t` on all `./data/*` directories before first run

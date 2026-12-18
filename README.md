# Enterprise Data Simulator

A simulator that produces a continuous stream of realistic business events from six enterprise systems, stores them in PostgreSQL, and exposes them through a FastAPI service with live streaming and history endpoints.

Use it to practice or demo real-time dashboards, change-data-capture (CDC) pipelines, and analytics without needing real company data.

## What it does

- **Generates events** from six independent source systems, all running at the same time:

  | Source | Represents |
  |--------|------------|
  | `crm` | Customers and sales activity |
  | `erp` | Orders and operations |
  | `finance` | Invoices and payments |
  | `hr` | Employee records |
  | `cloud` | Cloud infrastructure activity |
  | `files` | File and document activity |

- **Keeps IDs consistent.** Customers and employees are built once at startup, so an ID refers to the same customer or employee for as long as the simulator runs.
- **Stores everything** in one PostgreSQL `events` table.
- **Serves the data** through an API with Swagger docs and a live-stream endpoint.

## Tech stack

Python, FastAPI, SQLAlchemy (async) with asyncpg, PostgreSQL 16 (Docker), Faker, and a plain HTML dashboard.

## Project structure



## The events table

Every event, from any source, is one row:

| Column | Type | Meaning |
|--------|------|---------|
| `id` | string (UUID) | Unique event ID |
| `source` | string | One of the six sources |
| `event_type` | string | What happened, such as `order.created` |
| `payload` | JSON | The event's details |
| `created_at` | timestamp (UTC) | When it was stored |

## Getting started

### Prerequisites

- Python 3.11 or newer
- Docker Desktop
- Git

### 1. Install

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Configure

Create a `.env` file in the project root:

```
DATABASE_URL=postgresql+asyncpg://USER:PASSWORD@localhost:5432/DATABASE_NAME
```

Use the same user, password, and database name as in `docker-compose.yml`. If the password contains special characters, URL-encode them (for example `!` becomes `%21`). Never commit this file.

### 3. Start the database

```powershell
docker compose up -d
```

This starts PostgreSQL on port 5432 and Adminer, a web database viewer, at http://localhost:8080. In Adminer, choose System: PostgreSQL and Server: `db`.

### 4. Create the table

```powershell
python create_tables.py
```

### 5. Start the API

```powershell
uvicorn app.main:app --timeout-graceful-shutdown 2
```

Open http://localhost:8000/docs for the Swagger UI.

### 6. Start the generator

In a second terminal, with the same environment active:

```powershell
python -m app.generators.engine
```

Run it with `-m` from the project root so Python can find the `app` package. You should see lines like `Generated: erp -> order.created`. Stop it with Ctrl+C.

## API endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/stream/{source}` | GET | Live events as Server-Sent Events. Use `all` or any source name. Optional `limit` parameter. |
| `/history/{source}` | GET | Saved events from the database. Optional `limit` parameter. |
| `/docs` | GET | Interactive Swagger documentation |

The live stream shows events while the generator is running. When it is stopped, the stream stays connected but receives nothing, and the history endpoint still returns saved data.


## Related project

The AI-powered real-time dashboard in the separate `dashboard_build` project reads from this kind of database using change data capture: engine, database, change log, CDC reader, stream, dashboard. It includes its own copy of the generator, so it does not need this project to run.

## Security notes

- Keep `.env` out of Git. It is listed in `.gitignore`.
- The credentials in `docker-compose.yml` are for local development only. Do not reuse them anywhere real.
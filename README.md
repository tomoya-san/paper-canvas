# paper-canvas

Upload research PDFs, parse and embed them in a background worker, then find similar papers and cluster them.

## Prerequisites

- [Docker](https://www.docker.com/)
- [uv](https://docs.astral.sh/uv/)
- [just](https://just.systems/): `brew install just`

Create `backend/.env` from `backend/.env.example` and fill it in. The service settings below work for local development.

## Quick start

From the repo root:

```bash
just dev
```

This starts the containers, installs dependencies, applies migrations, then runs the API and one worker. Ctrl-C stops the API and worker; the containers keep running.

The API serves on http://localhost:8000 (interactive docs at http://localhost:8000/docs). The first run downloads the embedding model from Hugging Face, so the worker takes a while to start.

Run `just` to list every command:

| Command                    | What it does                                                                          |
| -------------------------- | ------------------------------------------------------------------------------------- |
| `just dev`                 | Set up, then run the API and one worker                                               |
| `just setup`               | Start containers, install dependencies, apply migrations                              |
| `just api` / `just worker` | Run one of them on its own; run `just worker` again in more terminals for parallelism |
| `just migrate`             | Apply database migrations                                                             |
| `just migration "message"` | Create a migration from model changes                                                 |
| `just stop`                | Stop containers, keep data                                                            |
| `just reset`               | Stop containers and delete all data (asks first)                                      |

## Services

| Service  | Port        | Notes                             |
| -------- | ----------- | --------------------------------- |
| Postgres | 5432        | db `paper_canvas`                 |
| Redis    | 6379        | job queue                         |
| S3       | 9000 / 9001 | 9000 = S3 API, 9001 = web console |

The API creates the S3 bucket on startup.

## Changing the database schema

Edit the models in `backend/app/db.py`, then:

```bash
just migration "describe the change"
just migrate
```

Read the generated file in `backend/migrations/versions/` before applying it. Autogenerate can't detect renames (it writes a drop plus an add, which loses data) or Postgres extensions.

# paper-canvas

Upload research PDFs, parse and embed them in a background worker, then find similar papers and cluster them.

## Start the infrastructure

From the repo root:

```bash
docker compose -f infra/docker-compose.yml up -d
```

| Service  | Port        | Notes                                                             |
| -------- | ----------- | ----------------------------------------------------------------- |
| Postgres | 5432        | user/password `paper`/`paper`, db `paper_canvas`                  |
| Redis    | 6379        | job queue                                                         |
| S3       | 9000 / 9001 | 9000 = S3 API, 9001 = web console (`rustfsadmin` / `rustfsadmin`) |

## Run the API and the worker

Run both from `backend/`, each in its own terminal.

**API server**

```bash
uv run uvicorn app.main:app --reload
```

On startup it creates the `vector` extension, the tables, and the S3 bucket. It serves on http://localhost:8000 (interactive docs at http://localhost:8000/docs).

**Background worker**

```bash
uv run python worker.py
```

The first run downloads the embedding model from Hugging Face, so it takes a while. Start more workers in extra terminals for parallelism.

## Stopping and resetting

```bash
docker compose -f infra/docker-compose.yml down       # stop, keep data
docker compose -f infra/docker-compose.yml down -v    # stop and delete all data
```

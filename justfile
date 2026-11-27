set shell := ["bash", "-euo", "pipefail", "-c"]

# An activated venv from another shell makes uv warn on every command; uv run
# finds backend/.venv on its own.
export VIRTUAL_ENV := ""

compose := "docker compose -f infra/docker-compose.yml"

[private]
default:
    @just --list

[doc("Start containers, install dependencies and apply migrations")]
setup: _require-env infra install migrate

[doc("Install backend dependencies")]
[working-directory("backend")]
install:
    uv sync

[doc("Set up, then run the API and one worker until Ctrl-C")]
dev: setup
    #!/usr/bin/env bash
    set -euo pipefail
    cd backend
    uv run uvicorn app.main:app --reload &
    api=$!
    uv run python worker.py &
    worker=$!
    trap 'kill "$api" "$worker" 2>/dev/null || true; wait' INT TERM EXIT
    echo "API: http://localhost:8000/docs  (Ctrl-C stops the API and worker; containers keep running)"
    # macOS ships bash 3.2, which has no `wait -n`. Polling means a crashed
    # worker also stops the API instead of leaving uploads unprocessed.
    while kill -0 "$api" 2>/dev/null && kill -0 "$worker" 2>/dev/null; do sleep 1; done
    echo "The API or worker exited; stopping the other." >&2

[doc("Run only the API server")]
[working-directory("backend")]
api: _require-env
    uv run uvicorn app.main:app --reload

[doc("Run only a worker; start several for parallelism")]
[working-directory("backend")]
worker: _require-env
    uv run python worker.py

[doc("Apply database migrations")]
[working-directory("backend")]
migrate: _require-env
    uv run alembic upgrade head

[doc("Create a migration from model changes; read it before applying")]
[working-directory("backend")]
migration message: _require-env
    uv run alembic revision --autogenerate -m "{{ message }}"

[doc("Start containers and wait for Postgres")]
infra:
    {{ compose }} up -d
    @for _ in $(seq 1 30); do {{ compose }} exec -T postgres pg_isready -q -U paper && exit 0; sleep 1; done; \
        echo "Postgres did not become ready within 30s." >&2; exit 1

[doc("Stop containers, keep data")]
stop:
    {{ compose }} down

[doc("Stop containers and delete all data")]
[confirm("Delete all papers, uploaded PDFs and queued jobs? [y/N]")]
reset:
    {{ compose }} down -v

_require-env:
    @test -f backend/.env || { echo "backend/.env is missing. Create it from backend/.env.example first." >&2; exit 1; }

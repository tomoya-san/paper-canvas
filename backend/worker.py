"""Start the background worker: `uv run python worker.py`.

Uses RQ's SimpleWorker, which runs jobs in this process instead of forking a
child per job. That avoids PyTorch fork crashes on macOS and keeps the
embedding model loaded between jobs. Run several of these for parallelism.
"""

from rq import SimpleWorker

from app.embeddings import load_model
from app.queue import queue, redis_conn

if __name__ == "__main__":
    load_model()  # load the embedding model once, before the first job
    SimpleWorker([queue], connection=redis_conn).work(with_scheduler=False)

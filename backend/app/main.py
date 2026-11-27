import uuid
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, HTTPException, UploadFile
from pydantic import BaseModel
from rq.job import Job
from sqlalchemy import select

from app.db import Paper, SessionLocal, init_db
from app.queue import queue, redis_conn
from app.storage import ensure_bucket, presigned_url, upload_pdf
from app.tasks import cluster_papers, parse_pdf


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    ensure_bucket()
    yield


app = FastAPI(title="paper-canvas", lifespan=lifespan)


class PaperOut(BaseModel):
    id: uuid.UUID
    filename: str
    title: str | None
    status: str
    error: str | None
    page_count: int | None
    cluster_id: int | None
    created_at: datetime

    model_config = {"from_attributes": True}


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/papers", response_model=PaperOut, status_code=202)
def upload_paper(file: UploadFile):
    if file.content_type != "application/pdf" and not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF files are accepted")
    if file.file.read(5) != b"%PDF-":
        raise HTTPException(400, "File is not a valid PDF")
    file.file.seek(0)

    key = f"papers/{uuid.uuid4()}.pdf"
    upload_pdf(file.file, key)
    with SessionLocal() as s:
        paper = Paper(filename=file.filename or "upload.pdf", object_key=key)
        s.add(paper)
        s.commit()
        queue.enqueue(parse_pdf, paper.id, job_timeout=600)
        return paper


@app.get("/papers", response_model=list[PaperOut])
def list_papers(cluster_id: int | None = None):
    with SessionLocal() as s:
        q = select(Paper).order_by(Paper.created_at.desc())
        if cluster_id is not None:
            q = q.where(Paper.cluster_id == cluster_id)
        return s.scalars(q).all()


@app.get("/papers/{paper_id}", response_model=PaperOut)
def get_paper(paper_id: uuid.UUID):
    with SessionLocal() as s:
        paper = s.get(Paper, paper_id)
        if paper is None:
            raise HTTPException(404, "Paper not found")
        return paper


@app.get("/papers/{paper_id}/file")
def get_paper_file(paper_id: uuid.UUID):
    with SessionLocal() as s:
        paper = s.get(Paper, paper_id)
        if paper is None:
            raise HTTPException(404, "Paper not found")
        return {"url": presigned_url(paper.object_key)}


@app.get("/papers/{paper_id}/similar", response_model=list[PaperOut])
def similar_papers(paper_id: uuid.UUID, limit: int = 10):
    with SessionLocal() as s:
        paper = s.get(Paper, paper_id)
        if paper is None:
            raise HTTPException(404, "Paper not found")
        if paper.embedding is None:
            raise HTTPException(409, "Paper has not been parsed yet")
        q = (
            select(Paper)
            .where(Paper.id != paper_id, Paper.embedding.is_not(None))
            .order_by(Paper.embedding.cosine_distance(paper.embedding))
            .limit(limit)
        )
        return s.scalars(q).all()


@app.post("/clusters", status_code=202)
def run_clustering(k: int = 8):
    job = queue.enqueue(cluster_papers, k, job_timeout=600)
    return {"job_id": job.id}


@app.get("/jobs/{job_id}")
def get_job(job_id: str):
    try:
        job = Job.fetch(job_id, connection=redis_conn)
    except Exception:
        raise HTTPException(404, "Job not found")
    return {"id": job.id, "status": job.get_status(), "result": job.return_value()}

"""Background jobs run by the RQ worker (see worker.py)."""

import uuid

import numpy as np
import pymupdf
from sklearn.cluster import KMeans
from sqlalchemy import select

from app.db import Paper, SessionLocal
from app.embeddings import embed_document
from app.storage import download_pdf


def parse_pdf(paper_id: uuid.UUID) -> None:
    with SessionLocal() as s:
        paper = s.get(Paper, paper_id)
        if paper is None:
            return
        try:
            data = download_pdf(paper.object_key)
            with pymupdf.open(stream=data, filetype="pdf") as doc:
                text = "\n".join(page.get_text() for page in doc)
                paper.page_count = doc.page_count
                paper.title = (doc.metadata or {}).get("title") or paper.filename
            # Postgres text columns can't hold NUL bytes, which some PDFs emit.
            paper.text = text.replace("\x00", "")
            paper.embedding = embed_document(paper.text)
            paper.status = "parsed"
            paper.error = None
        except Exception as e:
            paper.status = "failed"
            paper.error = f"{type(e).__name__}: {e}"[:2000]
            s.commit()
            raise
        s.commit()


def cluster_papers(k: int = 8) -> dict:
    with SessionLocal() as s:
        papers = s.scalars(select(Paper).where(Paper.embedding.is_not(None))).all()
        if not papers:
            return {"papers": 0, "clusters": 0}
        X = np.array([p.embedding for p in papers])
        n_clusters = max(1, min(k, len(papers)))
        labels = KMeans(n_clusters=n_clusters, n_init="auto", random_state=0).fit_predict(X)
        for paper, label in zip(papers, labels):
            paper.cluster_id = int(label)
        s.commit()
        return {"papers": len(papers), "clusters": n_clusters}

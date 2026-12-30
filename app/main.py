import hashlib
import io

from fastapi import FastAPI, HTTPException, UploadFile
from groq import APIError
from pydantic import BaseModel

from app.agent import run_agent
from app.db import connect
from app.ingest import chunk_pages, embed, extract_pages

app = FastAPI(title="DocPilot")
MAX_BYTES = 20 * 1024 * 1024


class Question(BaseModel):
    question: str


@app.get("/health")
def health():
    try:
        with connect() as conn:
            conn.execute("SELECT 1")
    except Exception:
        raise HTTPException(503, {"api": "up", "database": "down"})
    return {"api": "up", "database": "up"}


@app.post("/documents")
def upload(file: UploadFile):
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "File is over 20 MB.")
    if not data.startswith(b"%PDF"):
        raise HTTPException(400, "File is not a PDF.")

    digest = hashlib.sha256(data).hexdigest()
    with connect() as conn:
        existing = conn.execute(
            """SELECT d.id, d.page_count, COUNT(c.id)
               FROM documents d LEFT JOIN chunks c ON c.document_id = d.id
               WHERE d.sha256 = %s GROUP BY d.id""",
            (digest,),
        ).fetchone()
    if existing:
        return {"id": existing[0], "page_count": existing[1], "chunk_count": existing[2]}

    try:
        pages = extract_pages(io.BytesIO(data))
    except ValueError as error:
        raise HTTPException(422, str(error))
    except Exception:
        raise HTTPException(400, "Could not read this PDF.")

    chunks = chunk_pages(pages)
    vectors = embed([text for _, text in chunks])

    with connect() as conn:
        doc_id = conn.execute(
            """INSERT INTO documents (filename, sha256, page_count)
               VALUES (%s, %s, %s) RETURNING id""",
            (file.filename, digest, len(pages)),
        ).fetchone()[0]
        with conn.cursor() as cur:
            cur.executemany(
                """INSERT INTO chunks (document_id, page, content, embedding)
                   VALUES (%s, %s, %s, %s)""",
                [(doc_id, page, text, vector)
                 for (page, text), vector in zip(chunks, vectors)],
            )
    return {"id": doc_id, "page_count": len(pages), "chunk_count": len(chunks)}


@app.get("/documents")
def list_documents():
    with connect() as conn:
        rows = conn.execute(
            "SELECT id, filename, page_count FROM documents ORDER BY id"
        ).fetchall()
    return [{"id": r[0], "filename": r[1], "page_count": r[2]} for r in rows]


@app.delete("/documents/{doc_id}", status_code=204)
def delete_document(doc_id: int):
    with connect() as conn:
        deleted = conn.execute(
            "DELETE FROM documents WHERE id = %s", (doc_id,)
        ).rowcount
    if not deleted:
        raise HTTPException(404, "Document not found.")


@app.post("/ask")
def ask(body: Question):
    if not body.question.strip():
        raise HTTPException(422, "Question is empty.")
    try:
        return run_agent(body.question)
    except APIError:
        raise HTTPException(503, "The language model is unavailable. Try again.")
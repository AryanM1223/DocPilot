import sys

from app.db import connect
from app.ingest import embed


def search(question, k=5):
    q = embed([question])[0]
    with connect() as conn:
        rows = conn.execute(
            """SELECT c.id, d.filename, c.page, c.content,
                      1 - (c.embedding <=> %(q)s::vector) AS similarity
               FROM chunks c JOIN documents d ON d.id = c.document_id
               ORDER BY c.embedding <=> %(q)s::vector
               LIMIT %(k)s""",
            {"q": q, "k": k},
        ).fetchall()
    return [
        {"chunk_id": r[0], "filename": r[1], "page": r[2],
         "text": r[3], "similarity": round(r[4], 3)}
        for r in rows
    ]


if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv()
    for hit in search(sys.argv[1]):
        print(hit["similarity"], hit["filename"], "page", hit["page"])
        print("   ", hit["text"][:150].replace("\n", " "))
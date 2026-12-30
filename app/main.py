from fastapi import FastAPI, HTTPException

from app.db import connect

app = FastAPI(title="DocPilot")


@app.get("/health")
def health():
    try:
        with connect() as conn:
            conn.execute("SELECT 1")
    except Exception:
        raise HTTPException(503, {"api": "up", "database": "down"})
    return {"api": "up", "database": "up"}
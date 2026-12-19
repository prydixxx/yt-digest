import os
import sqlite3
import threading
from contextlib import closing

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import pipeline

DB = os.path.join(pipeline.DATA, "journal.db")
TOKEN = os.environ["APP_TOKEN"]
GDOCS_WEBHOOK = os.environ.get("GDOCS_WEBHOOK_URL")  # Apps Script (apps_script/Code.gs)

app = FastAPI()


def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c


with closing(db()) as c:
    c.execute("""CREATE TABLE IF NOT EXISTS entries(
        id INTEGER PRIMARY KEY, url TEXT, title TEXT, channel TEXT, duration INT,
        status TEXT, error TEXT, transcript TEXT, summary TEXT, gdoc_url TEXT,
        created TEXT DEFAULT CURRENT_TIMESTAMP)""")
    c.commit()


def auth(x_token: str = Header(None), token: str = Query(None)):
    if (x_token or token) != TOKEN:
        raise HTTPException(401)


def update(eid, **kw):
    with closing(db()) as c:
        c.execute(f"UPDATE entries SET {', '.join(k + '=?' for k in kw)} WHERE id=?",
                  (*kw.values(), eid))
        c.commit()


def process(eid: int, url: str):
    try:
        update(eid, status="pobieranie")
        audio, meta = pipeline.download_audio(url, eid)
        update(eid, status="transkrypcja", **meta)
        text = pipeline.transcribe(audio)
        update(eid, status="streszczanie", transcript=text)
        update(eid, status="gotowe", summary=pipeline.summarize(meta["title"], text))
    except Exception as e:  # noqa: BLE001
        update(eid, status="błąd", error=str(e)[-1000:])


class NewJob(BaseModel):
    url: str


@app.post("/api/entries", dependencies=[Depends(auth)])
def create(job: NewJob):
    with closing(db()) as c:
        eid = c.execute("INSERT INTO entries(url, status) VALUES(?, 'w kolejce')",
                        (job.url,)).lastrowid
        c.commit()
    threading.Thread(target=process, args=(eid, job.url), daemon=True).start()
    return {"id": eid}


@app.get("/api/entries", dependencies=[Depends(auth)])
def list_entries():
    with closing(db()) as c:
        rows = c.execute("SELECT id, url, title, channel, duration, status, created "
                         "FROM entries ORDER BY id DESC").fetchall()
    return [dict(r) for r in rows]


@app.get("/api/entries/{eid}", dependencies=[Depends(auth)])
def get_entry(eid: int):
    with closing(db()) as c:
        r = c.execute("SELECT * FROM entries WHERE id=?", (eid,)).fetchone()
    if not r:
        raise HTTPException(404)
    return dict(r)


@app.delete("/api/entries/{eid}", dependencies=[Depends(auth)])
def delete_entry(eid: int):
    with closing(db()) as c:
        c.execute("DELETE FROM entries WHERE id=?", (eid,))
        c.commit()
    path = os.path.join(pipeline.AUDIO_DIR, f"{eid}.mp3")
    if os.path.exists(path):
        os.remove(path)
    return {"ok": True}


@app.get("/api/entries/{eid}/audio", dependencies=[Depends(auth)])
def audio(eid: int):
    path = os.path.join(pipeline.AUDIO_DIR, f"{eid}.mp3")
    if not os.path.exists(path):
        raise HTTPException(404)
    return FileResponse(path, media_type="audio/mpeg", filename=f"audio_{eid}.mp3")


@app.post("/api/entries/{eid}/gdoc", dependencies=[Depends(auth)])
def to_gdoc(eid: int):
    if not GDOCS_WEBHOOK:
        raise HTTPException(400, "Brak GDOCS_WEBHOOK_URL")
    e = get_entry(eid)
    r = httpx.post(GDOCS_WEBHOOK, follow_redirects=True, timeout=60, json={
        "secret": os.environ.get("GDOCS_SECRET", ""), "title": e["title"], "url": e["url"],
        "summary": e["summary"], "transcript": e["transcript"]})
    r.raise_for_status()
    doc_url = r.json()["url"]
    update(eid, gdoc_url=doc_url)
    return {"url": doc_url}


app.mount("/", StaticFiles(directory=os.path.join(os.path.dirname(__file__), "static"),
                           html=True), name="static")

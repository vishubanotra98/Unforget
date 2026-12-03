from dotenv import load_dotenv
from fastapi import FastAPI
from pydantic import BaseModel, HttpUrl
from worker import process_link

load_dotenv()

app = FastAPI(title="Unforget")


class SaveRequest(BaseModel):
    url: HttpUrl


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/saves")
def create_save(payload: SaveRequest):
    task = process_link.delay(str(payload.url))
    return {"task_id": task.id, "status": "queued"}


@app.get("/saves/{task_id}")
def get_save_status(task_id: str):
    result = process_link.AsyncResult(task_id)
    if result.failed():
        return {"status": "FAILED", "error": str(result.result)}
    return {
        "status": result.status,
        "result": result.result if result.ready() else None,
    }

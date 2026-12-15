import os

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="inventory-api")
APP_VERSION = os.getenv("APP_VERSION", "dev")

# Хранилище в памяти: при перезапуске пода данные сбрасываются
items: list[dict] = [
    {"id": 1, "name": "Switch 24 ports", "location": "server-room"},
    {"id": 2, "name": "Patch cable 1m", "location": "storage"},
]


class ItemIn(BaseModel):
    name: str
    location: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/version")
def version():
    return {"version": APP_VERSION}


@app.get("/items")
def list_items():
    return items


@app.post("/items", status_code=201)
def create_item(item: ItemIn):
    new_id = max((i["id"] for i in items), default=0) + 1
    record = {"id": new_id, **item.model_dump()}
    items.append(record)
    return record
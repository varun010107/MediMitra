"""Expose the live selection in the model catalog of the pinned TrustSkin API."""
from contextlib import asynccontextmanager
import os

from fastapi import APIRouter, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend import main as trustskin


@asynccontextmanager
async def lifespan(app):
    # Mounted FastAPI applications do not receive lifespan events automatically.
    if not os.environ.get("TRUSTSKIN_SELECTION"):
        os.environ["TRUSTSKIN_SELECTION"] = "improve_model_selection.json"
    async with trustskin.lifespan(trustskin.app):
        yield


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_methods=["GET", "POST"], allow_headers=["Content-Type"])
catalog = APIRouter()


@catalog.get("/models")
def models():
    # The upstream catalog still marks the historical lesion_ce model active.
    info = trustskin.model_info()
    entries = [entry for entry in trustskin.models() if entry["id"] != info["experiment"]]
    for entry in entries:
        entry["service_enabled"] = False
    active = dict(id=info["experiment"], architecture=info["architecture_name"],
                  service_enabled=True, validation=info["validation_metrics"],
                  note=f'{info["preprocessing"]["size"][0]} px · validation-calibrated scores')
    return [active, *entries]


@catalog.get("/models/{model_id}")
def model_details(model_id: str):
    for entry in models():
        if entry["id"] == model_id:
            return entry
    raise HTTPException(404, "Unknown model")


for prefix in ("", "/api", "/api/v1"):
    app.include_router(catalog, prefix=prefix)
app.mount("/", trustskin.app)

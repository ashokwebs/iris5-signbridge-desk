"""FastAPI server for SignBridge Desk (IRIS 5 Sign-Speak Hackathon)."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel

from .service import DEMO_ASL_SCENARIOS, DESK_PROFILES, SignBridgeService

WEB_DIR = Path(__file__).resolve().parents[2] / "web"

app = FastAPI(title="SignBridge Desk — IRIS 5 Sign-Speak", version="0.1.0")
service = SignBridgeService()


class ScenarioRequest(BaseModel):
    scenario_id: str


class ReplyRequest(BaseModel):
    text: str
    desk_mode: str = "clinic"


@app.get("/")
def index() -> FileResponse:
    return FileResponse(WEB_DIR / "index.html")


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "mode": service.mode,
        "model": service.model,
        "webrtc_ready": bool(service.api_key),
    }


@app.get("/api/bootstrap")
def bootstrap() -> dict:
    return {
        "mode": service.mode,
        "model": service.model,
        "desks": DESK_PROFILES,
        "scenarios": {k: v["english_text"] for k, v in DEMO_ASL_SCENARIOS.items()},
    }


@app.post("/api/scenario")
def run_scenario(req: ScenarioRequest) -> dict:
    try:
        return service.run_scenario(req.scenario_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/recognize")
async def recognize(
    file: UploadFile = File(...),
    desk_mode: str = Form("clinic"),
) -> dict:
    data = await file.read()
    try:
        return await service.recognize_video(data, filename=file.filename or "clip.webm", desk_mode=desk_mode)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/reply")
def staff_reply(req: ReplyRequest) -> dict:
    try:
        return service.build_staff_reply(req.text, desk_mode=req.desk_mode)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

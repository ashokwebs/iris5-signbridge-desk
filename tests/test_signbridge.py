from fastapi.testclient import TestClient

from signbridge_desk.server import app
from signbridge_desk.service import build_signspeak_payload, classify_triage_intent


def test_emergency_triage_classification():
    res = classify_triage_intent("I have chest pain and trouble breathing", ["CHEST", "PAIN"])
    assert res["intent"] == "EMERGENCY_TRIAGE"
    assert res["priority"] == "CRITICAL"
    assert "chest pain" in res["urgent_hits"]


def test_payload_builder_encodes_video():
    payload = build_signspeak_payload(b"fake-webm-bytes", filename="test.webm", desk_mode="clinic")
    assert payload["model"] == "iris.5"
    assert payload["input"]["filename"] == "test.webm"
    assert len(payload["input"]["data"]) > 0


def test_api_scenarios_upload_and_reply():
    client = TestClient(app)
    assert client.get("/api/health").status_code == 200

    sc = client.post("/api/scenario", json={"scenario_id": "chest_pain_emergency"})
    assert sc.status_code == 200
    assert sc.json()["triage"]["priority"] == "CRITICAL"

    up = client.post(
        "/api/recognize",
        files={"file": ("sample.webm", b"dummy-video-data", "video/webm")},
        data={"desk_mode": "pharmacy"},
    )
    assert up.status_code == 200
    assert up.json()["desk_mode"] == "pharmacy"

    rep = client.post("/api/reply", json={"text": "Nurse is coming to room 2 now", "desk_mode": "clinic"})
    assert rep.status_code == 200
    assert "NURSE" in rep.json()["slg_gloss_preview"]

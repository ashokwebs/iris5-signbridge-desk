"""SignBridge Desk — IRIS 5 Sign-Speak integration and Deaf-accessibility front-desk triage."""

from __future__ import annotations

import base64
import os
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

import httpx


DESK_PROFILES: dict[str, dict[str, Any]] = {
    "clinic": {
        "name": "Clinic & Emergency Triage Desk",
        "quick_replies": [
            {"id": "intake_id", "text": "Please show your ID or appointment card.", "gloss": "SHOW ID CARD PLEASE"},
            {"id": "interpreter", "text": "Connecting a qualified ASL video interpreter now.", "gloss": "WAIT INTERPRETER CONNECT NOW"},
            {"id": "emergency", "text": "Staff alerted. Nurse is coming to room 1 immediately.", "gloss": "NURSE COME NOW ROOM ONE"},
            {"id": "pain_scale", "text": "Can you point to your pain level (1-10) on the screen?", "gloss": "POINT PAIN NUMBER ONE TO TEN"},
        ],
    },
    "pharmacy": {
        "name": "Pharmacy Pickup Counter",
        "quick_replies": [
            {"id": "dob", "text": "Please confirm your date of birth on the pad.", "gloss": "CONFIRM BIRTHDAY WRITE"},
            {"id": "ready_10", "text": "Your prescription will be ready in 10 minutes.", "gloss": "MEDICINE READY TEN MINUTE"},
            {"id": "dosage", "text": "Written dosage instructions are printed for you.", "gloss": "PAPER SHOW HOW TAKE MEDICINE"},
        ],
    },
    "public_desk": {
        "name": "Public / Campus Service Counter",
        "quick_replies": [
            {"id": "form_help", "text": "You do not need to call by phone. We can handle it here.", "gloss": "NO PHONE NEED HELP HERE"},
            {"id": "ticket", "text": "Your request is logged. You will receive SMS updates.", "gloss": "DONE TEXT MESSAGE SEND YOU"},
            {"id": "clarify", "text": "Please sign again slowly or type if you prefer.", "gloss": "SIGN AGAIN SLOW OR TYPE"},
        ],
    },
}

DEMO_ASL_SCENARIOS: dict[str, dict[str, Any]] = {
    "chest_pain_emergency": {
        "gloss_tokens": ["CHEST", "PAIN", "HARD", "BREATHE", "NOW", "HELP"],
        "english_text": "I have chest pain and trouble breathing right now. I need help.",
        "confidence": 0.94,
        "desk": "clinic",
    },
    "vri_interpreter": {
        "gloss_tokens": ["MY", "APPOINTMENT", "TWO", "OCLOCK", "NEED", "INTERPRETER"],
        "english_text": "My appointment is at 2:00. I need an ASL interpreter.",
        "confidence": 0.91,
        "desk": "clinic",
    },
    "pharmacy_refill": {
        "gloss_tokens": ["NEED", "REFILL", "ASTHMA", "INHALER", "NO", "PHONE", "CALL"],
        "english_text": "I need a refill for my asthma inhaler. Please do not require a phone call.",
        "confidence": 0.93,
        "desk": "pharmacy",
    },
    "campus_badge": {
        "gloss_tokens": ["LOST", "STUDENT", "CARD", "NEED", "NEW", "TODAY"],
        "english_text": "I lost my student ID card and need a replacement today.",
        "confidence": 0.89,
        "desk": "public_desk",
    },
}

URGENT_TERMS = {
    "chest pain",
    "trouble breathing",
    "hard breathe",
    "bleeding",
    "allergic",
    "emergency",
    "faint",
    "dizzy",
    "stroke",
    "911",
}


def classify_triage_intent(text: str, gloss_tokens: list[str] | None = None) -> dict[str, Any]:
    """Classify recognized ASL text into actionable front-desk intent and priority."""
    combined = f"{text} {' '.join(gloss_tokens or [])}".lower()
    urgent_hits = sorted(term for term in URGENT_TERMS if term in combined)
    if urgent_hits:
        return {
            "intent": "EMERGENCY_TRIAGE",
            "priority": "CRITICAL",
            "urgent_hits": urgent_hits,
            "recommended_action": "Escalate immediately to on-duty clinical staff; display large-print confirmation.",
        }
    if "interpreter" in combined:
        return {
            "intent": "INTERPRETER_REQUEST",
            "priority": "HIGH",
            "urgent_hits": [],
            "recommended_action": "Initiate VRI / certified ASL interpreter handoff without voice-phone barriers.",
        }
    if any(w in combined for w in ("refill", "prescription", "inhaler", "medicine", "pharmacy")):
        return {
            "intent": "PRESCRIPTION_ASSIST",
            "priority": "NORMAL",
            "urgent_hits": [],
            "recommended_action": "Verify DOB visually and provide written/SLG-captioned pickup timeline.",
        }
    if any(w in combined for w in ("appointment", "check in", "doctor")):
        return {
            "intent": "APPOINTMENT_CHECKIN",
            "priority": "NORMAL",
            "urgent_hits": [],
            "recommended_action": "Complete visual check-in and confirm wait-time alert via screen/SMS.",
        }
    return {
        "intent": "GENERAL_ASSISTANCE",
        "priority": "NORMAL",
        "urgent_hits": [],
        "recommended_action": "Respond using high-contrast text cards and Sign-Speak SLG prompt.",
    }


def build_signspeak_payload(
    video_bytes: bytes,
    filename: str = "clip.webm",
    model: str = "iris.5",
    desk_mode: str = "clinic",
) -> dict[str, Any]:
    """Build a Sign-Speak IRIS 5 REST recognition request payload."""
    encoded = base64.b64encode(video_bytes).decode("ascii")
    return {
        "model": model,
        "input": {
            "type": "video_base64",
            "filename": filename,
            "data": encoded,
        },
        "options": {
            "return_gloss": True,
            "domain_hint": desk_mode,
        },
    }


@dataclass
class SignBridgeService:
    """Handles Sign-Speak IRIS 5 recognition (live API or offline demo fallback) and desk turns."""

    api_key: str = field(default_factory=lambda: os.getenv("SIGN_SPEAK_API_KEY", "").strip())
    api_base: str = field(
        default_factory=lambda: os.getenv("SIGN_SPEAK_API_URL", "https://api.sign-speak.com/v1").rstrip("/")
    )
    model: str = field(default_factory=lambda: os.getenv("SIGN_SPEAK_MODEL", "iris.5"))

    @property
    def mode(self) -> str:
        return "live_api" if self.api_key else "offline_demo"

    async def recognize_video(
        self,
        video_bytes: bytes,
        filename: str = "clip.webm",
        desk_mode: str = "clinic",
    ) -> dict[str, Any]:
        """Send video clip to Sign-Speak IRIS 5 REST API if configured, else return honest demo guidance."""
        if not video_bytes:
            raise ValueError("Uploaded video clip is empty.")
        if desk_mode not in DESK_PROFILES:
            desk_mode = "clinic"

        if self.api_key:
            payload = build_signspeak_payload(video_bytes, filename=filename, model=self.model, desk_mode=desk_mode)
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(f"{self.api_base}/recognize", json=payload, headers=headers)
                resp.raise_for_status()
                raw = resp.json()
            text = str(raw.get("text") or raw.get("transcript") or "").strip()
            gloss = list(raw.get("gloss") or [])
            confidence = float(raw.get("confidence", 0.0))
            source = f"sign-speak:{self.model}"
        else:
            # Deterministic offline demo fallback when SIGN_SPEAK_API_KEY is not configured.
            fallback_key = "pharmacy_refill" if desk_mode == "pharmacy" else (
                "campus_badge" if desk_mode == "public_desk" else "vri_interpreter"
            )
            demo = DEMO_ASL_SCENARIOS[fallback_key]
            text = demo["english_text"]
            gloss = list(demo["gloss_tokens"])
            confidence = float(demo["confidence"])
            source = "offline_demo_simulator (set SIGN_SPEAK_API_KEY for live IRIS 5 inference)"

        triage = classify_triage_intent(text, gloss)
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "mode": self.mode,
            "source": source,
            "desk_mode": desk_mode,
            "recognized_text": text,
            "gloss_tokens": gloss,
            "confidence": confidence,
            "triage": triage,
            "webrtc_endpoint": f"{self.api_base}/webrtc/session",
        }

    def run_scenario(self, scenario_id: str) -> dict[str, Any]:
        """Run one of the reproducible Deaf-accessibility front-desk ASL scenarios."""
        if scenario_id not in DEMO_ASL_SCENARIOS:
            raise KeyError(f"Unknown scenario '{scenario_id}'.")
        sc = DEMO_ASL_SCENARIOS[scenario_id]
        triage = classify_triage_intent(sc["english_text"], sc["gloss_tokens"])
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "mode": self.mode,
            "source": "reproducible_asl_scenario",
            "scenario_id": scenario_id,
            "desk_mode": sc["desk"],
            "recognized_text": sc["english_text"],
            "gloss_tokens": sc["gloss_tokens"],
            "confidence": sc["confidence"],
            "triage": triage,
            "slg_response_options": DESK_PROFILES[sc["desk"]]["quick_replies"],
        }

    def build_staff_reply(self, text: str, desk_mode: str = "clinic") -> dict[str, Any]:
        """Format a staff text reply into high-contrast captions and Sign-Speak slg.3 metadata."""
        cleaned = text.strip()
        if not cleaned:
            raise ValueError("Reply text cannot be empty.")
        # Simple readable gloss preview for non-signing staff when slg.3 API key is absent.
        stop = {"a", "an", "the", "is", "are", "to", "for", "of", "on", "with"}
        words = [w.strip(".,!?").upper() for w in cleaned.split()]
        gloss_preview = " ".join(w for w in words if w and w.lower() not in stop) or cleaned.upper()
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "desk_mode": desk_mode,
            "staff_text": cleaned,
            "slg_model": "slg.3",
            "slg_gloss_preview": gloss_preview,
            "live_slg_available": bool(self.api_key),
        }

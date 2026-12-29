# SignBridge Desk — IRIS 5 Sign-Speak Hackathon

Deaf-accessible front-desk, clinic triage, and pharmacy counter kiosk powered by **Sign-Speak IRIS 5** (`iris.5` REST/WebRTC recognition + `slg.3` sign response support).

## Why This Matters for the Deaf Community
Deaf and hard-of-hearing patients frequently hit three real-world walls at clinics, pharmacies, and public desks:
1. "Call this number to book or refill" phone-only workflows
2. Delayed or unavailable ASL interpreters during urgent intake
3. Small-font or verbal-only counter directions

SignBridge Desk replaces voice-only check-in with high-contrast large-print captions, urgent ASL triage escalation (chest pain / breathing distress), one-tap interpreter requests, and bidirectional staff replies.

## Quick Start

```bash
cd /home/charizard/hackathons/iris5-signbridge-desk
pip install -r requirements.txt
# Optional: set your Sign-Speak IRIS 5 API key for live inference (runs offline demo fallback without it)
# export SIGN_SPEAK_API_KEY="your-key"
PYTHONPATH=src uvicorn signbridge_desk.server:app --host 127.0.0.1 --port 8010
```

Open **http://127.0.0.1:8010**.

## Run Tests

```bash
PYTHONPATH=src pytest -v
```

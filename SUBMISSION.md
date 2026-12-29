# IRIS 5 Hackathon (Sign-Speak) — Submission Notes

- **Deadline:** December 31, 2026 (11:59 PM ET)
- **Project:** SignBridge Desk

## Live Sign-Speak Integration Setup (Before Recording ≤3 Min Demo Video)
1. Export your pre-registered developer key (`SIGN_SPEAK_API_KEY`) and confirm endpoint URL (`SIGN_SPEAK_API_URL`, default `https://api.sign-speak.com/v1`).
2. Start the server (`uvicorn signbridge_desk.server:app`) and verify the header badge switches to `LIVE Sign-Speak iris.5`.
3. Record a ≤3-minute demo showing:
   - Emergency ASL check-in (`CRITICAL` chest pain escalation)
   - Pharmacy refill without phone-call requirement
   - Live video clip recognition via IRIS 5 + staff high-contrast reply

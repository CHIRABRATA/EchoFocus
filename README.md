# EchoFocus

> **Don't just hear the room. Choose whose voice matters.**

EchoFocus is a local-first, privacy-preserving AI audio-visual speech separation workbench. Given a video with overlapping speakers, EchoFocus tracks each face, associates active speech with lip motion, and isolates the selected target speaker's voice locally on consumer hardware.

## Current Milestone
- **Checkpoint 1 — Project Foundation** (FastAPI backend, React + TypeScript + Vite dashboard, structured logging, live hardware & dependency health API).

## Local Setup

### Backend
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pip install --no-cache-dir -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
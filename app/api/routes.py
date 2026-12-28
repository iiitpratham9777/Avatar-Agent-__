from __future__ import annotations
import uuid
from fastapi import APIRouter, HTTPException, Request
import httpx
from app.config import get_settings
from app.memory.session import get_session_store

router = APIRouter()


@router.get("/health")
async def health():
    return {"status": "ok"}


@router.post("/sessions")
async def create_session():
    store = get_session_store()
    sid = str(uuid.uuid4())
    store.create(sid)
    return {"session_id": sid}


@router.get("/sessions/{session_id}")
async def get_session(session_id: str):
    store = get_session_store()
    s = store.get(session_id)
    if not s:
        raise HTTPException(status_code=404, detail="not_found")
    return {
        "session_id": s.session_id,
        "state": s.state.state.value,
        "state_version": s.state.state_version,
        "created_at": s.created_at,
        "remaining_minutes": s.machine.remaining_minutes(),
    }

@router.post("/transcribe")
async def transcribe_audio(request: Request):
    """Transcribe a short browser-recorded voice answer when browser STT fails."""
    settings = get_settings()
    if not settings.llm_api_key:
        raise HTTPException(
            status_code=503,
            detail="Browser speech recognition is unavailable. Set LLM_API_KEY in .env to enable voice fallback, or type your answer.",
        )

    audio = await request.body()
    if not audio:
        raise HTTPException(status_code=400, detail="No audio was received.")
    if len(audio) > 25 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Audio is too large. Record a shorter answer.")

    content_type = request.headers.get("content-type", "audio/webm").split(";")[0].strip()
    extensions = {
        "audio/webm": "webm",
        "audio/ogg": "ogg",
        "audio/mp4": "mp4",
        "audio/mpeg": "mp3",
        "audio/wav": "wav",
        "audio/x-wav": "wav",
    }
    extension = extensions.get(content_type, "webm")
    language = request.query_params.get("language", "")
    data = {"model": settings.stt_model}
    if language.startswith("hi"):
        data["language"] = "hi"
    elif language.startswith("en"):
        data["language"] = "en"

    try:
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                f"{settings.llm_base_url.rstrip('/')}/audio/transcriptions",
                headers={"Authorization": f"Bearer {settings.llm_api_key}"},
                data=data,
                files={"file": (f"voice.{extension}", audio, content_type)},
            )
            response.raise_for_status()
            result = response.json()
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail="The transcription service could not process this recording. Check the API key and connection, or type your answer.") from exc
    except (ValueError, KeyError):
        raise HTTPException(status_code=502, detail="The transcription service returned an invalid response.")

    text = result.get("text", "").strip()
    if not text:
        raise HTTPException(status_code=422, detail="No speech was recognized. Try again or type your answer.")
    return {"text": text}




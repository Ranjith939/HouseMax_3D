"""AI generation for the Design Studio.

Uses OpenAI image editing (settings.OPENAI_IMAGE_MODEL) when OPENAI_API_KEY is configured. Without a key the
studio stays in an explicit "not connected" development state: it never fabricates a result.
Generation runs in a background thread and the page polls for status; in production move this to a task
queue (Celery/RQ) so worker restarts don't drop jobs (stale jobs are marked failed after 10 minutes).
"""

import base64
import io
import logging
import threading

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import close_old_connections
from django.utils import timezone
from PIL import Image, ImageOps

from .models import BUDGETS, PALETTES, DesignSession

log = logging.getLogger(__name__)
MAX_EDGE = 2048


def generation_available():
    return bool(settings.OPENAI_API_KEY) and settings.STUDIO_GENERATION_ENABLED


def normalise_upload(uploaded):
    """Verify the upload is a real image, drop EXIF (location data), fix orientation and cap its size."""
    img = Image.open(uploaded)
    img.verify()
    uploaded.seek(0)
    img = ImageOps.exif_transpose(Image.open(uploaded)).convert("RGB")
    img.thumbnail((MAX_EDGE, MAX_EDGE))
    out = io.BytesIO()
    img.save(out, "JPEG", quality=90, optimize=True)
    return ContentFile(out.getvalue(), name="room.jpg")


def build_prompt(session):
    lines = [
        f"Redesign this {session.get_room_type_display().lower()} as a {session.get_style_display().lower()} interior.",
        "Keep the room's architecture, walls, windows, doors, ceiling height and the camera viewpoint "
        "exactly as in the photo.",
    ]
    if session.palette:
        name, colours = PALETTES[session.palette]
        lines.append(f"Colour palette: {name} ({', '.join(colours)}).")
    finishes = list(session.materials.values_list("name", flat=True))
    if finishes:
        lines.append(f"Materials and finishes: {', '.join(finishes)}.")
    if session.furniture:
        lines.append(f"Furniture: {'; '.join(session.furniture_labels)}.")
    if session.budget:
        lines.append(f"Budget level: {dict(BUDGETS)[session.budget].lower()}.")
    if session.notes:
        lines.append(f"Client notes: {session.notes.strip()}")
    lines.append("Photorealistic interior photograph, natural light, no people, no text, no logos.")
    return " ".join(lines)


def _run(session_id):
    session = DesignSession.objects.get(pk=session_id)
    try:
        from openai import OpenAI

        client = OpenAI(api_key=settings.OPENAI_API_KEY, timeout=180)
        with session.room_photo.open("rb") as fh:
            result = client.images.edit(
                model=settings.OPENAI_IMAGE_MODEL, image=("room.jpg", fh.read(), "image/jpeg"),
                prompt=session.prompt, size="1536x1024",
            )
        data = base64.b64decode(result.data[0].b64_json)
        session.result_image.save("result.png", ContentFile(data), save=False)
        session.status = DesignSession.Status.COMPLETED
        session.provider = f"OpenAI {settings.OPENAI_IMAGE_MODEL}"
        session.error = ""
    except Exception as exc:  # noqa: BLE001 - surface any provider failure to the user as a failed job
        log.exception("Studio generation failed for %s", session_id)
        session.status = DesignSession.Status.FAILED
        session.error = _friendly_error(exc)
    session.save()


def _run_in_thread(session_id):
    # background threads get their own DB connection; release it when done
    close_old_connections()
    try:
        _run(session_id)
    finally:
        close_old_connections()


def _friendly_error(exc):
    text = str(exc).lower()
    if "safety" in text or "moderation" in text:
        return "The image service declined this photo. Try a different photo of the room."
    if "rate" in text or "429" in text:
        return "The image service is busy right now. Please try again in a minute."
    return "The image service couldn't complete this design. Please try again."


def start_generation(session, run_async=True):
    session.prompt = build_prompt(session)
    session.status = DesignSession.Status.PROCESSING
    session.error = ""
    session.generation_started_at = timezone.now()
    session.save()
    if run_async:
        threading.Thread(target=_run_in_thread, args=(session.pk,), daemon=True).start()
    else:
        _run(session.pk)

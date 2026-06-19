"""Validate uploaded audio: type, size, duration, corruption."""
import io
from dataclasses import dataclass

from mutagen import File as MutagenFile

from app.core.config import settings


@dataclass
class AudioValidationResult:
    ok: bool
    duration_seconds: float | None
    errors: list[str]


def validate_audio(filename: str, data: bytes, mime_type: str) -> AudioValidationResult:
    errors: list[str] = []

    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in settings.allowed_types:
        errors.append(f"Unsupported file type '.{ext}'. Allowed: {sorted(settings.allowed_types)}")

    size_mb = len(data) / (1024 * 1024)
    if size_mb > settings.MAX_UPLOAD_MB:
        errors.append(f"File too large ({size_mb:.1f} MB > {settings.MAX_UPLOAD_MB} MB)")
    if len(data) == 0:
        errors.append("Empty file")

    duration = None
    try:
        mf = MutagenFile(io.BytesIO(data))
        if mf is None or not getattr(mf, "info", None):
            errors.append("Corrupt or unreadable audio (no decodable stream)")
        else:
            duration = float(mf.info.length)
            if duration < settings.MIN_DURATION_SECONDS:
                errors.append(
                    f"Call too short ({duration:.0f}s < {settings.MIN_DURATION_SECONDS}s minimum)"
                )
    except Exception as exc:  # noqa: BLE001
        errors.append(f"Failed to parse audio: {exc}")

    return AudioValidationResult(ok=not errors, duration_seconds=duration, errors=errors)

"""Verify ElevenLabs + Groq API keys cheaply (no big spends)."""
import requests
from app.core.config import settings


def main():
    # ElevenLabs
    try:
        r = requests.get("https://api.elevenlabs.io/v1/user",
                         headers={"xi-api-key": settings.ELEVENLABS_API_KEY}, timeout=20)
        print(f"ELEVENLABS /v1/user -> {r.status_code} {r.text[:200]}")
    except Exception as e:  # noqa: BLE001
        print("ELEVENLABS FAILED:", repr(e)[:200])

    # Groq (list models is free)
    try:
        r = requests.get("https://api.groq.com/openai/v1/models",
                         headers={"Authorization": f"Bearer {settings.GROQ_API_KEY}"}, timeout=20)
        ok = r.status_code == 200
        n = len(r.json().get("data", [])) if ok else "-"
        print(f"GROQ /models -> {r.status_code} (models: {n})")
        if not ok:
            print("   body:", r.text[:200])
    except Exception as e:  # noqa: BLE001
        print("GROQ FAILED:", repr(e)[:200])


if __name__ == "__main__":
    main()

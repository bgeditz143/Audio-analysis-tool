"""Generate a short 2-speaker MR<->Doctor sample call via ElevenLabs TTS.

Used only to smoke-test the analysis pipeline end to end. Writes sample_call.mp3.
"""
from app.services.transcription import settings
from elevenlabs.client import ElevenLabs

MR_VOICE = "pNInz6obpgDQGcFmaJgB"      # Adam
DOC_VOICE = "21m00Tcm4TlvDq8ikWAM"     # Rachel

DIALOGUE = [
    (MR_VOICE, "Good morning Doctor, I am Rahul from ABC Pharma. Thank you for your time today."),
    (DOC_VOICE, "Good morning Rahul. Yes, please go ahead."),
    (MR_VOICE, "Today I would like to discuss our product Gluconorm for type two diabetes "
               "management. It has shown strong efficacy in lowering HbA1c with a favorable "
               "safety profile."),
    (DOC_VOICE, "That sounds interesting, but the product seems quite expensive compared to "
                "what I currently prescribe."),
    (MR_VOICE, "I understand the cost concern. When you consider the improved patient outcomes "
               "and reduced complications, the cost benefit ratio is actually very favorable. "
               "I can share the clinical study data with you."),
    (DOC_VOICE, "Alright, please send me the clinical literature and I will review it."),
    (MR_VOICE, "Absolutely Doctor. I will email the studies today and follow up next week. "
               "Thank you so much for your time."),
]


def main():
    # Request raw PCM (16kHz/16-bit/mono) per segment, concatenate, wrap in ONE
    # WAV header so duration metadata is correct (byte-concatenated MP3s confuse
    # duration parsers). This keeps the two distinct speaker voices for diarization.
    import wave

    client = ElevenLabs(api_key=settings.ELEVENLABS_API_KEY)
    pcm = bytearray()
    for voice, text in DIALOGUE:
        audio = client.text_to_speech.convert(
            voice_id=voice, model_id="eleven_multilingual_v2",
            text=text, output_format="pcm_16000",
        )
        for part in audio:
            pcm.extend(part)

    with wave.open("sample_call.wav", "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)        # 16-bit
        w.setframerate(16000)
        w.writeframes(bytes(pcm))
    secs = len(pcm) / 2 / 16000
    print(f"Wrote sample_call.wav ({len(pcm)} PCM bytes, ~{secs:.1f}s)")


if __name__ == "__main__":
    main()

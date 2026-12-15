"""Optional TTS backends. SceneForge works without any of them:
bring your own voiceover file, or render silent-timed scenes.

Supported, in order of preference:
  edge-tts   (pip install edge-tts)  - free neural voices, word timings
  espeak-ng / espeak                  - fully offline fallback
"""
import asyncio
import os
import shutil
import subprocess


def available_backend():
    try:
        import edge_tts  # noqa: F401
        return "edge-tts"
    except ImportError:
        pass
    for name in ("espeak-ng", "espeak"):
        if shutil.which(name):
            return name
    return None


def synthesize(text, out_path, voice="en-US-GuyNeural", rate="+0%"):
    backend = available_backend()
    if backend == "edge-tts":
        import edge_tts

        async def _run():
            await edge_tts.Communicate(text, voice, rate=rate).save(out_path)

        asyncio.run(_run())
        return out_path
    if backend in ("espeak-ng", "espeak"):
        wav = out_path if out_path.endswith(".wav") else out_path + ".wav"
        subprocess.run([backend, "-s", "155", "-w", wav, text], check=True)
        if wav != out_path:
            subprocess.run(["ffmpeg", "-y", "-i", wav, out_path],
                           check=True, capture_output=True)
            os.remove(wav)
        return out_path
    raise RuntimeError(
        "No TTS backend found. Install one: pip install edge-tts "
        "(or apt install espeak-ng), or pass --audio your-voiceover.mp3")

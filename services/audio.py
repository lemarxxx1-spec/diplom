from __future__ import annotations

import asyncio
import hashlib
import subprocess
import tempfile
import threading
from pathlib import Path

from PyQt6.QtCore import QUrl
from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer

from ui.assets import asset_path

AUDIO_PROFILE = "child_v1"
CHILD_VOICE = "ru-RU-SvetlanaNeural"
CHILD_RATE = "+15%"
CHILD_PITCH = "+45Hz"


class AudioPlayer:
    def __init__(self) -> None:
        self._player = QMediaPlayer()
        self._audio = QAudioOutput()
        self._player.setAudioOutput(self._audio)

    def play_file(self, path: Path) -> None:
        if not path.exists():
            return
        self._player.setSource(QUrl.fromLocalFile(str(path.resolve())))
        self._player.play()

    def stop(self) -> None:
        self._player.stop()


def _profile_marker(path: Path) -> Path:
    return path.with_suffix(path.suffix + ".profile")


def _has_current_audio(path: Path) -> bool:
    marker = _profile_marker(path)
    return (
        path.exists()
        and path.stat().st_size > 0
        and marker.exists()
        and marker.read_text(encoding="utf-8").strip() == AUDIO_PROFILE
    )


def _write_profile(path: Path) -> None:
    _profile_marker(path).write_text(AUDIO_PROFILE, encoding="utf-8")


def _escape_xml(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


async def _edge_tts_save(text: str, out: Path) -> bool:
    import edge_tts

    communicate = edge_tts.Communicate(
        text,
        CHILD_VOICE,
        rate=CHILD_RATE,
        pitch=CHILD_PITCH,
    )
    await communicate.save(str(out))
    return out.exists() and out.stat().st_size > 0


def _sapi_child_wav(text: str, out: Path) -> bool:
    ssml = (
        "<speak version='1.0' xml:lang='ru-RU'>"
        f"<prosody pitch='+45%' rate='1.12'>{_escape_xml(text)}</prosody>"
        "</speak>"
    )
    with tempfile.NamedTemporaryFile(
        mode="w",
        suffix=".ssml",
        delete=False,
        encoding="utf-8",
    ) as handle:
        handle.write(ssml)
        ssml_path = Path(handle.name)

    try:
        ps = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            "foreach ($v in $s.GetInstalledVoices()) { "
            "  if ($v.VoiceInfo.Culture.Name -eq 'ru-RU') { "
            "    $s.SelectVoice($v.VoiceInfo.Name); break "
            "  } "
            "} "
            f"$s.SetOutputToWaveFile('{out}'); "
            f"$xml = Get-Content -Raw -Encoding UTF8 '{ssml_path}'; "
            "$s.SpeakSsml($xml); "
            "$s.Dispose()"
        )
        subprocess.run(
            ["powershell", "-Command", ps],
            check=True,
            capture_output=True,
            timeout=60,
        )
        return out.exists() and out.stat().st_size > 0
    except Exception:
        return False
    finally:
        ssml_path.unlink(missing_ok=True)


def _pyttsx3_child_wav(text: str, out: Path) -> bool:
    import pyttsx3

    engine = pyttsx3.init()
    for voice in engine.getProperty("voices"):
        if "ru" in voice.id.lower() or "russian" in voice.name.lower():
            engine.setProperty("voice", voice.id)
            break
    engine.setProperty("rate", 195)
    engine.save_to_file(text, str(out))
    engine.runAndWait()
    return out.exists() and out.stat().st_size > 0


def _generate_child_audio(text: str, out: Path) -> bool:
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()
    _profile_marker(out).unlink(missing_ok=True)

    try:
        if asyncio.run(_edge_tts_save(text, out)):
            _write_profile(out)
            return True
    except Exception:
        pass

    if _sapi_child_wav(text, out):
        _write_profile(out)
        return True

    if _pyttsx3_child_wav(text, out):
        _write_profile(out)
        return True

    return False


def _audio_path_for_text(text: str, relative_out: str) -> Path:
    """Отдельный файл на каждый уникальный текст условия."""
    base = asset_path(relative_out)
    digest = hashlib.sha256(text.strip().encode("utf-8")).hexdigest()[:10]
    return base.parent / f"{base.stem}_{digest}{base.suffix}"


def ensure_instruction_audio(text: str, relative_out: str) -> Path:
    out = _audio_path_for_text(text, relative_out)
    if _has_current_audio(out):
        return out
    _generate_child_audio(text, out)
    return out


def speak_lesson_instruction(lesson_json: dict, player: AudioPlayer) -> None:
    rel = lesson_json.get("instruction_audio", "")
    text = lesson_json.get("instruction", "")
    if not rel or not text:
        return

    def _work() -> None:
        path = ensure_instruction_audio(text, rel)
        if path.exists():
            player.play_file(path)

    threading.Thread(target=_work, daemon=True).start()

"""
tts_manager.py
Çevrimdışı sesli okuma (Text-to-Speech) yöneticisi.
Windows'ta yerleşik System.Speech.Synthesis (SAPI5) kullanarak kelimeleri
arayüzü dondurmadan arka planda okur.
"""

import logging
import subprocess
import sys
import threading

logger = logging.getLogger(__name__)


class TTSManager:
    """Kelimeleri sesli okuyan çevrimdışı yardımcı."""

    def __init__(self, enabled: bool = True):
        self.enabled = bool(enabled)
        self._lock = threading.Lock()
        self._current_proc: subprocess.Popen | None = None

    def set_enabled(self, enabled: bool):
        self.enabled = bool(enabled)

    def speak(self, text: str):
        """Verilen Türkçe metni arka planda sesli okur."""
        text = (text or "").strip()
        if not text or sys.platform != "win32":
            return

        def _worker():
            safe = text.replace("'", "''").replace('"', "")
            ps_script = (
                "Add-Type -AssemblyName System.Speech; "
                "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                "$tr = $s.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Culture.Name -like 'tr*' } | Select-Object -First 1; "
                "if ($tr) { $s.SelectVoice($tr.VoiceInfo.Name) }; "
                "$s.Rate = -1; "
                f"$s.Speak('{safe}');"
            )
            creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            try:
                with self._lock:
                    if self._current_proc and self._current_proc.poll() is None:
                        self._current_proc.terminate()
                    self._current_proc = subprocess.Popen(
                        ["powershell", "-NoProfile", "-Command", ps_script],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        creationflags=creation_flags,
                    )
            except Exception as exc:
                logger.debug("TTS okuma hatası: %s", exc)

        threading.Thread(target=_worker, daemon=True).start()

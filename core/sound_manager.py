"""
sound_manager.py
Ses efektleri yöneticisi.
Windows'ta winsound kullanarak .wav ses efektlerini arayüzü dondurmadan asenkron çalar.
"""

import logging
import os

logger = logging.getLogger(__name__)

try:
    import winsound
    _WINSOUND_AVAILABLE = True
except ImportError:
    winsound = None
    _WINSOUND_AVAILABLE = False


class SoundManager:
    """Uygulama ses efektlerini yönetir."""

    def __init__(self, sounds_dir: str, enabled: bool = True):
        self.sounds_dir = sounds_dir
        self.enabled = bool(enabled)

    def set_enabled(self, enabled: bool):
        self.enabled = bool(enabled)

    def play(self, name: str):
        """Verilen addaki .wav dosyasını asenkron olarak çalar."""
        if not self.enabled or not _WINSOUND_AVAILABLE:
            return
        wav_path = os.path.join(self.sounds_dir, f"{name}.wav")
        if not os.path.exists(wav_path):
            return
        try:
            winsound.PlaySound(
                wav_path,
                winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT,
            )
        except Exception as exc:
            logger.debug("Ses çalma hatası (%s): %s", name, exc)

"""
scoring.py
Oyun puanlama motoru.

Puan kuralları:
  - Her doğru cevap: +1 temel puan
  - 3'lü seri: +2 bonus puan
  - 5'li seri: +5 bonus puan
  - 10'lu seri: +10 bonus puan
  Yanlış cevapta seri sıfırlanır. Bonuslar aynı seri için yalnızca bir kez verilir.
"""

import logging

logger = logging.getLogger(__name__)

# (streak_eşiği, bonus_puan, mesaj)
_BONUSES = [
    (10, 10, "10 Doğru Seri Bonusu: +10 Puan!"),
    (5, 5, "5 Doğru Seri Bonusu: +5 Puan!"),
    (3, 2, "3 Doğru Seri Bonusu: +2 Puan!"),
]


class ScoringEngine:
    """Puan, seri ve bonus hesaplama motoru."""

    def __init__(self):
        self.reset()

    def add_correct(self, time_remaining: float = 0) -> int:
        """Doğru cevap ekler; puan, seri ve uygun tek seferlik bonusu hesaplar."""
        self._correct += 1
        self._current_streak += 1
        self._longest_streak = max(self._longest_streak, self._current_streak)

        if time_remaining and time_remaining > 0:
            self._timed_correct += 1

        earned = 1  # Temel puan
        bonus = self._check_and_apply_bonus()
        earned += bonus
        self._score += earned
        return earned

    def add_wrong(self):
        """Yanlış cevap ekler; seriyi ve mevcut seri bonus takibini sıfırlar."""
        self._wrong += 1
        self._current_streak = 0
        self._last_bonus_message = None
        self._awarded_thresholds.clear()

    def add_skipped(self):
        """Boş bırakılan (pas geçilen) soruyu kaydeder; seriyi sıfırlar."""
        self._skipped += 1
        self._current_streak = 0
        self._last_bonus_message = None
        self._awarded_thresholds.clear()

    def get_bonus_message(self) -> str | None:
        """Son doğru cevapta kazanılan bonus mesajını döner."""
        return self._last_bonus_message

    def get_summary(self) -> dict:
        """Oturum puan özetini döner."""
        return {
            "score": self._score,
            "correct": self._correct,
            "wrong": self._wrong,
            "skipped": self._skipped,
            "current_streak": self._current_streak,
            "longest_streak": self._longest_streak,
            "bonuses_earned": self._bonuses_earned,
            "timed_correct": self._timed_correct,
        }

    def reset(self):
        """Tüm sayaçları sıfırlar."""
        self._score = 0
        self._correct = 0
        self._wrong = 0
        self._skipped = 0
        self._current_streak = 0
        self._longest_streak = 0
        self._bonuses_earned = 0
        self._timed_correct = 0
        self._last_bonus_message = None
        self._awarded_thresholds: set[int] = set()

    def _check_and_apply_bonus(self) -> int:
        """Mevcut seri için henüz verilmemiş eşik bonusunu uygular."""
        self._last_bonus_message = None
        for threshold, bonus, message in _BONUSES:
            if (
                self._current_streak >= threshold
                and threshold not in self._awarded_thresholds
            ):
                self._awarded_thresholds.add(threshold)
                self._bonuses_earned += bonus
                self._last_bonus_message = message
                return bonus
        return 0

"""
achievements.py
Başarı (rozet) sistemi.

Oturum sonrası kazanılan yeni başarıları tespit eder ve
veritabanına kaydeder.
"""

import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class AchievementSystem:
    """Oyun başarılarını tanımlar, kontrol eder ve kaydeder."""

    # ------------------------------------------------------------------
    # Başarı tanımları
    # ------------------------------------------------------------------
    ACHIEVEMENTS = [
        {
            "id": "kelime_merakli",
            "name": "Kelime Meraklısı",
            "description": "10 doğru cevap",
            "type": "cumulative_correct",
            "threshold": 10,
        },
        {
            "id": "kelime_avci",
            "name": "Kelime Avcısı",
            "description": "50 doğru cevap",
            "type": "cumulative_correct",
            "threshold": 50,
        },
        {
            "id": "sozluk_usta",
            "name": "Sözlük Ustası",
            "description": "100 doğru cevap",
            "type": "cumulative_correct",
            "threshold": 100,
        },
        {
            "id": "turkce_uzman",
            "name": "Türkçe Uzmanı",
            "description": "500 doğru cevap",
            "type": "cumulative_correct",
            "threshold": 500,
        },
        {
            "id": "hizli_dusunen",
            "name": "Hızlı Düşünen",
            "description": "Süre bitmeden 10 soruyu doğru cevapla",
            "type": "session_timed_correct",
            "threshold": 10,
        },
        {
            "id": "kusursuz_yarisma",
            "name": "Kusursuz Yarışmacı",
            "description": "Bir yarışmayı hiç yanlış yapmadan tamamla",
            "type": "session_no_wrong",
            "threshold": 1,
        },
        {
            "id": "seri_usta",
            "name": "Seri Ustası",
            "description": "Arka arkaya 10 doğru cevap",
            "type": "streak",
            "threshold": 10,
        },
    ]

    def __init__(self, db_manager):
        """
        Args:
            db_manager: DatabaseManager örneği
        """
        self.db = db_manager

    # ------------------------------------------------------------------
    # Oturum kontrolü
    # ------------------------------------------------------------------

    def check_session_achievements(self, session_data, stats):
        """
        Oturum bittikten sonra yeni kazanılan başarıları döner ve kaydeder.

        Args:
            session_data (dict): Oturum verisi.
                Beklenen anahtarlar:
                  - correct (int): Bu oturumdaki doğru sayısı
                  - wrong (int): Bu oturumdaki yanlış sayısı
                  - longest_streak (int): Bu oturumdaki en uzun seri
                  - timed_correct (int, opsiyonel): Süre dolmadan verilen doğru sayısı
            stats (dict): Güncel kümülatif istatistikler (get_statistics() çıktısı).
                Beklenen anahtar: total_correct (int)

        Returns:
            list[dict]: Bu oturumda yeni kazanılan başarı sözlükleri
        """
        already_earned = {a["achievement_id"] for a in self.db.get_achievements()}
        newly_earned = []

        total_correct = stats.get("total_correct", 0)
        session_correct = session_data.get("correct", 0)
        session_wrong = session_data.get("wrong", 0)
        session_skipped = session_data.get("skipped", 0)
        longest_streak = session_data.get("longest_streak", 0)
        timed_correct = session_data.get("timed_correct", 0)

        for ach in self.ACHIEVEMENTS:
            ach_id = ach["id"]
            if ach_id in already_earned:
                continue

            earned = False
            ach_type = ach["type"]

            if ach_type == "cumulative_correct":
                earned = total_correct >= ach["threshold"]

            elif ach_type == "session_timed_correct":
                earned = timed_correct >= ach["threshold"]

            elif ach_type == "session_no_wrong":
                # Tum sorular dogru, hic yanlis ve bos yok
                earned = session_wrong == 0 and session_skipped == 0 and session_correct > 0

            elif ach_type == "streak":
                earned = longest_streak >= ach["threshold"]

            if earned:
                if self.db.add_achievement(ach_id):
                    newly_earned.append(ach)
                    logger.info("Yeni başarı kazanıldı: %s (%s)", ach["name"], ach_id)

        return newly_earned

    # ------------------------------------------------------------------
    # Tüm başarılar listesi
    # ------------------------------------------------------------------

    def get_all_achievements(self):
        """
        Tüm başarıları ve hangilerinin kazanıldığını döner.

        Returns:
            list[dict]: Her başarı için:
                {id, name, description, type, threshold, earned (bool), earned_at (str|None)}
        """
        earned_map = {
            a["achievement_id"]: a.get("earned_at")
            for a in self.db.get_achievements()
        }

        result = []
        for ach in self.ACHIEVEMENTS:
            ach_id = ach["id"]
            is_earned = ach_id in earned_map
            result.append(
                {
                    **ach,
                    "earned": is_earned,
                    "earned_at": earned_map.get(ach_id),
                }
            )

        return result

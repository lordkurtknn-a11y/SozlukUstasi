"""
tdk_manager.py
Türk Dil Kurumu (TDK) Güncel Türkçe Sözlük veri doğrulama ve kaynak kontrol modülü.

ÖNEMLİ BİLGİ:
    TDK'nın (https://sozluk.gov.tr) dış geliştiriciler için herkese açık,
    belgelenmiş bir resmi REST API'si bulunmamaktadır. TDK'nın erişim ve
    kullanım koşullarına saygı gereği yetkisiz otomatik veri çekimi (scraping)
    veya varmış gibi gösterilen sahte API uç noktaları kullanılmamaktadır.
    Kelime verileri TDK Güncel Türkçe Sözlük esas alınarak hazırlanmış yerel
    JSON/GZIP ve SQLite (database/sozluk.db) deposundan çevrimdışı sunulur.
"""

import logging

logger = logging.getLogger(__name__)

try:
    import requests as _requests
    _REQUESTS_AVAILABLE = True
except ImportError:
    _requests = None
    _REQUESTS_AVAILABLE = False

TDK_HOME_URL = "https://sozluk.gov.tr"
_TIMEOUT_SECONDS = 4


class TDKManager:
    """TDK kaynak durumu kontrolü ve kelime veri bütünlüğü doğrulama sınıfı."""

    @staticmethod
    def verify_word_entry(word_data: dict) -> bool:
        """
        Bir kelime kaydının kullanıcıya gösterilmeden önce eksiksiz ve
        tutarlı olduğunu doğrular. Eksik/hatalı veri gösterilmesini engeller.
        """
        if not isinstance(word_data, dict):
            return False

        word = str(word_data.get("word", "")).strip()
        meaning = str(word_data.get("meaning", "")).strip()
        correct_spelling = str(word_data.get("correct_spelling", "")).strip()
        difficulty = str(word_data.get("difficulty", "")).strip().lower()
        wrong_spellings = word_data.get("wrong_spellings", [])

        if len(word) < 3 or not meaning or not correct_spelling:
            return False
        if difficulty not in ("kolay", "orta", "zor"):
            return False
        if not isinstance(wrong_spellings, list):
            return False

        # Eğer kayıtlı wrong_spellings varsa hiçbiri doğru yazılışla aynı olmamalı;
        # toplu içe aktarılan kayıtlarda liste boş olabilir (WordManager dinamik üretir).
        for w in wrong_spellings:
            if str(w).strip() == correct_spelling:
                return False

        return True

    @staticmethod
    def get_tdk_reference_url() -> str:
        """TDK Güncel Türkçe Sözlük resmi web adresini döner."""
        return TDK_HOME_URL

    def get_word_info(self, word: str):
        """
        TDK resmi bir açık geliştirici API'si sunmadığından canlı API çağrısı yapmaz;
        her zaman None döner ve yerel doğrulanmış veritabanının kullanıldığını bildirir.
        """
        logger.info(
            "TDK resmi açık API sunmadığından '%s' için yerel TDK-kaynaklı veritabanı kullanılıyor.",
            word,
        )
        return None

    def check_source_status(self) -> dict:
        """
        TDK web kaynağının (https://sozluk.gov.tr) erişilebilirliğini kontrol eder.
        Erişilemiyorsa bunu açıkça bildirir ve çevrimdışı modun aktif olduğunu belirtir.
        """
        if not _REQUESTS_AVAILABLE:
            return {
                "reachable": False,
                "source_url": TDK_HOME_URL,
                "status_text": "Çevrimdışı Mod (requests kütüphanesi yüklü değil)",
                "detail": (
                    "İnternet bağlantısı kontrol edilemedi. Uygulama tamamen "
                    "çevrimdışı SQLite/JSON TDK sözlük veritabanı ile çalışmaktadır."
                ),
            }

        try:
            resp = _requests.head(
                TDK_HOME_URL,
                timeout=_TIMEOUT_SECONDS,
                allow_redirects=True,
                headers={"User-Agent": "SozlukUstasi-EgitimProjesi/1.0"},
            )
            if resp.status_code < 400:
                return {
                    "reachable": True,
                    "source_url": TDK_HOME_URL,
                    "status_text": "TDK Web Kaynağı Erişilebilir (sozluk.gov.tr)",
                    "detail": (
                        "TDK Güncel Türkçe Sözlük web sitesi erişilebilir durumda. "
                        "TDK resmi API sunmadığından sorular doğrulanmış yerel "
                        "SQLite veri tabanından hızlı ve kesintisiz sunulur."
                    ),
                }
            return {
                "reachable": False,
                "source_url": TDK_HOME_URL,
                "status_text": f"TDK Kaynağına Erişilemedi (HTTP {resp.status_code})",
                "detail": (
                    "TDK web kaynağına şu anda erişilemiyor. Çevrimdışı SQLite "
                    "kelime veritabanı sorunsuz şekilde kullanılmaya devam ediyor."
                ),
            }
        except Exception as exc:
            logger.debug("TDK kaynak erişim kontrolü başarısız: %s", exc)
            return {
                "reachable": False,
                "source_url": TDK_HOME_URL,
                "status_text": "TDK Kaynağına Erişilemiyor (Çevrimdışı)",
                "detail": (
                    "İnternet bağlantısı yok veya TDK sunucusuna ulaşılamıyor. "
                    "Uygulama çevrimdışı yerel SQLite veri tabanıyla çalışmaktadır."
                ),
            }

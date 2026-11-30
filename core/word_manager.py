"""
word_manager.py
Kelime yönetimi: ölçeklenebilir quiz/öğrenme kelime seçimi,
aynı türden/uzunluktan zorlayıcı anlam çeldiricileri ve
TDK yazım kılavuzu tuzaklarına dayalı zorlu yazım hatası üretimi.
"""

import logging
import random
from pathlib import Path

from core.tdk_manager import TDKManager

logger = logging.getLogger(__name__)


class WordManager:
    """Kelime seçimi, zorlayıcı seçenek üretimi ve veri yükleme işlemlerini yönetir."""

    # İnce/kalın ve yumuşak/sert TDK yazım tuzakları (önce en sinsi olanlar)
    _SUBTLE_ACCENT_SWAPS = [
        ("â", "a"), ("î", "i"), ("û", "u"),
        ("a", "â"), ("i", "î"), ("u", "û"),
    ]
    _CLASSIC_TRAPS = [
        ("nb", "mb"), ("mb", "nb"),
        ("nl", "ln"), ("ln", "nl"),
        ("sp", "sb"), ("sb", "sp"),
        ("pt", "bt"), ("bt", "pt"),
        ("şt", "şd"), ("st", "zd"),
        ("ks", "kz"), ("ğ", "y"), ("ğ", ""),
        ("ı", "i"), ("i", "ı"), ("ş", "s"), ("ç", "c"),
        ("ö", "o"), ("ü", "u"),
    ]
    _END_CONSONANT_SWAPS = {"t": "d", "d": "t", "p": "b", "b": "p", "c": "ç", "ç": "c", "k": "g"}

    def __init__(self, db_manager):
        self.db = db_manager

    # ------------------------------------------------------------------
    # Quiz ve Öğrenme Modu
    # ------------------------------------------------------------------

    def get_quiz_words(self, difficulty: str | None, count: int) -> list[dict]:
        """En az gösterilmiş kelimelere öncelik vererek rastgele, tekrarsız kelimeler seçer."""
        fetch_limit = max(int(count) + 12, int(int(count) * 1.3))
        candidates = self.db.get_words(
            difficulty=difficulty,
            limit=fetch_limit,
            prioritize_least_shown=True,
        )
        valid_words = [w for w in candidates if TDKManager.verify_word_entry(w)]
        if not valid_words:
            logger.warning("Veritabanında geçerli kelime bulunamadı (difficulty=%s).", difficulty)
            return []
        return valid_words[: min(int(count), len(valid_words))]

    def get_learning_words(self, difficulty: str | None = None, limit: int = 200) -> list[dict]:
        """Öğrenme modu için doğrulanmış kelimeleri rastgele ve tekrarsız sırayla döner."""
        raw_words = self.db.get_words(
            difficulty=difficulty,
            limit=limit,
            prioritize_least_shown=True,
        )
        valid_words = [w for w in raw_words if TDKManager.verify_word_entry(w)]
        random.shuffle(valid_words)
        return valid_words

    # ------------------------------------------------------------------
    # Zorlayıcı Yanlış Anlam Seçenekleri (Tür + Uzunluk Eşleştirmeli)
    # ------------------------------------------------------------------

    @staticmethod
    def _is_infinitive_meaning(text: str) -> bool:
        t = text.strip().rstrip(".,;").lower()
        return t.endswith(("mak", "mek"))

    def generate_wrong_meanings(self, correct_word: dict, all_words: list[dict], count: int = 3) -> list[str]:
        """
        Aday anlamlar arasından aynı dil bilgisi yapısına (mastar/isim-sıfat)
        ve benzer uzunluğa sahip en çeldirici yanlış anlamları seçer.
        """
        correct_id = correct_word.get("id")
        correct_meaning = str(correct_word.get("meaning", "")).strip()
        target_inf = self._is_infinitive_meaning(correct_meaning)
        target_len = len(correct_meaning)

        seen = {correct_meaning}
        same_type = []
        other_type = []

        for w in all_words:
            m = str(w.get("meaning", "")).strip()
            if w.get("id") == correct_id or not m or m in seen:
                continue
            seen.add(m)
            len_diff = abs(len(m) - target_len)
            if self._is_infinitive_meaning(m) == target_inf:
                same_type.append((len_diff, m))
            else:
                other_type.append((len_diff, m))

        # Uzunluk açısından en yakın aday havuzundan rastgele seç (tahmin edilmeyi zorlaştırır)
        same_type.sort(key=lambda x: x[0])
        other_type.sort(key=lambda x: x[0])

        pool = [m for _, m in same_type[: max(18, count * 6)]]
        if len(pool) < count:
            pool.extend(m for _, m in same_type[len(pool):])
        if len(pool) < count:
            pool.extend(m for _, m in other_type[: max(12, count * 4)])

        if len(pool) < count:
            count = len(pool)

        return random.sample(pool, count)

    # ------------------------------------------------------------------
    # Zorlayıcı Türkçe Yazım Hatası Üretici
    # ------------------------------------------------------------------

    def generate_spelling_options(self, word_data: dict) -> dict:
        """
        Doğru yazılış ile birbirine çok benzeyen 3 sinsi yanlış yazılış üretir.
        """
        correct = str(word_data.get("correct_spelling") or word_data.get("word", "")).strip()
        raw_wrongs = word_data.get("wrong_spellings", [])

        wrongs: list[str] = []
        seen = {correct}
        for w in raw_wrongs:
            cand = str(w).strip()
            if cand and cand not in seen:
                seen.add(cand)
                wrongs.append(cand)
            if len(wrongs) == 3:
                break

        if len(wrongs) < 3:
            auto_wrongs = self._generate_realistic_misspellings(
                correct, count=3 - len(wrongs), exclude=seen
            )
            wrongs.extend(auto_wrongs)

        options = [correct] + wrongs[:3]
        random.shuffle(options)
        correct_index = options.index(correct)

        return {
            "options": options,
            "correct_index": correct_index,
            "correct_spelling": correct,
        }

    def _generate_realistic_misspellings(
        self, word: str, count: int = 3, exclude: set[str] | None = None
    ) -> list[str]:
        """TDK Yazım Kılavuzu tuzaklarına uygun, ayırt edilmesi zor yazılışlar üretir."""
        seen = set(exclude or set())
        seen.add(word)
        candidates: list[str] = []

        def try_add(cand: str):
            cand = cand.strip()
            if cand and cand not in seen and len(cand) >= 2:
                seen.add(cand)
                candidates.append(cand)

        # 1. Düzeltme işareti tuzakları (â/a, î/i, û/u)
        for src, dst in self._SUBTLE_ACCENT_SWAPS:
            if src in word:
                idx = word.find(src)
                try_add(word[:idx] + dst + word[idx + len(src):])

        # 2. Çift ünsüzü teke indirme / tek ünsüzü ikizleştirme (en sinsi imla hataları)
        for i in range(len(word) - 1):
            if word[i] == word[i + 1] and word[i].isalpha():
                try_add(word[:i] + word[i + 1:])
        double_targets = ("k", "l", "m", "n", "r", "s", "t", "z", "f")
        for i in range(1, len(word) - 1):
            if word[i] in double_targets and word[i] != word[i - 1] and word[i] != word[i + 1]:
                try_add(word[:i] + word[i] + word[i:])

        # 3. Kelime sonu ünsüz sertleşme/yumuşama tuzakları (t/d, p/b, c/ç, k/g)
        if word and word[-1] in self._END_CONSONANT_SWAPS:
            try_add(word[:-1] + self._END_CONSONANT_SWAPS[word[-1]])

        # 4. Klasik TDK yazım tuzakları (orta/son kısımlarda tek karakter değişimi)
        for src, dst in self._CLASSIC_TRAPS:
            start_pos = 1 if len(word) > 4 else 0
            pos = word.find(src, start_pos)
            if pos != -1:
                try_add(word[:pos] + dst + word[pos + len(src):])

        # 5. İnce/kalın ünlü kayması (orta hecelerde)
        vowel_swaps = [("a", "e"), ("e", "a"), ("ı", "u"), ("u", "ı"), ("i", "ü"), ("ü", "i")]
        for i in range(1, len(word)):
            for src, dst in vowel_swaps:
                if word[i] == src:
                    try_add(word[:i] + dst + word[i + 1:])

        # 6. Son çare yedek
        while len(candidates) < count:
            fallback = word + ("ı" if word[-1] not in ("a", "e", "ı", "i", "o", "ö", "u", "ü") else "n")
            if fallback in seen:
                fallback = fallback + "k"
            try_add(fallback)

        # İlk bulunan sinsi hatalar öncelikli olsun; çeşitlilik için ilk 6 içinden seç
        top_pool = candidates[: max(count, 6)]
        return random.sample(top_pool, min(count, len(top_pool)))

    # ------------------------------------------------------------------
    # JSON / CSV yükleme
    # ------------------------------------------------------------------

    def load_words_from_json(self, json_path: str | Path, update_existing: bool = True) -> int:
        return self.db.import_words_from_json(str(json_path), update_existing=update_existing)

    def load_words_from_csv(self, csv_path: str | Path, update_existing: bool = False) -> int:
        return self.db.import_words_from_csv(str(csv_path), update_existing=update_existing)

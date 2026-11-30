"""
quiz_engine.py
Yarışma (quiz) akışını, tüm oyun modlarını (Anlam, Doğru Yazılış, Bitişik/Ayrı,
Türkçe Karşılık, Eş/Zıt Anlam, Deyimler, Yanlış Tekrarı, Karışık, Maraton),
cevap/zaman aşımı değerlendirmeyi ve sonuç üretimini yönetir.
"""

import logging
import random

logger = logging.getLogger(__name__)

MODE_ALIASES = {
    "meaning": "anlam",
    "anlam": "anlam",
    "spelling": "yazim",
    "yazim": "yazim",
    "bitisik": "bitisik",
    "karsilik": "karsilik",
    "es_zit": "es_zit",
    "deyim": "deyim",
    "yanlis_tekrar": "yanlis_tekrar",
    "karisik": "karisik",
    "maraton": "maraton",
}


class QuizEngine:
    """Tek bir yarışma oturumunun yaşam döngüsünü yönetir."""

    def __init__(
        self,
        db_manager,
        word_manager,
        scoring_engine,
        mode: str,
        difficulty: str | None,
        question_count: int,
    ):
        self.db = db_manager
        self.wm = word_manager
        self.se = scoring_engine
        self.mode = MODE_ALIASES.get(mode, "anlam")
        self.difficulty = difficulty
        self.question_count = int(question_count)

        self._words: list[dict] = []
        self._distractor_pool: list[dict] = []
        self._questions: list[dict] = []
        self._current_index: int = -1
        self._questions_data: list[dict] = []
        self._answered_indices: set[int] = set()
        self._finished: bool = False

    def start(self):
        """Seçilen moda göre tekrarsız soruları hazırlar."""
        self.se.reset()
        self._questions_data = []
        self._answered_indices = set()
        self._finished = False

        if self.mode == "bitisik":
            pairs = self.db.get_bitisik_words(difficulty=self.difficulty, limit=self.question_count)
            if not pairs:
                raise ValueError("Bitişik/Ayrı modu için yeterli soru bulunamadı.")
            self._questions = [self._build_bitisik_question(p) for p in pairs]
            self._current_index = 0
            return

        if self.mode in ("karsilik", "es_zit", "deyim"):
            all_items = self.db.get_extra_questions(self.mode)
            if not all_items:
                raise ValueError(f"'{self.mode}' modu için soru bulunamadı.")
            selected = all_items[: min(self.question_count, len(all_items))]
            self._questions = [self._build_extra_question(it, all_items) for it in selected]
            self._current_index = 0
            return

        if self.mode == "yanlis_tekrar":
            wrong_items = self.db.get_wrong_words(limit=self.question_count)
            if not wrong_items:
                raise ValueError(
                    "Yanlış defterinizde henüz kelime yok! Yarışmalarda yanlış yaptığınız kelimeler burada toplanır."
                )
            self._distractor_pool = self.db.get_words(limit=120, prioritize_least_shown=False)
            self._questions = [self._build_word_question(w, "anlam") for w in wrong_items]
            self._current_index = 0
            return

        if self.mode in ("karisik", "maraton"):
            target = 80 if self.mode == "maraton" else self.question_count
            self._questions = self._build_mixed_questions(target)
            if not self._questions:
                raise ValueError("Yarışma için yeterli soru bulunamadı.")
            self._current_index = 0
            return

        # Standart 'anlam' veya 'yazim'
        self._words = self.wm.get_quiz_words(self.difficulty, self.question_count)
        if not self._words:
            raise ValueError("Yarışma için yeterli kelime bulunamadı.")

        if self.mode != "yazim":
            distractor_limit = max(200, len(self._words) * 8)
            self._distractor_pool = self.db.get_words(
                difficulty=self.difficulty,
                limit=distractor_limit,
                prioritize_least_shown=False,
            )
            if len(self._distractor_pool) < 40:
                self._distractor_pool = self.db.get_words(
                    limit=distractor_limit,
                    prioritize_least_shown=False,
                )
        else:
            self._distractor_pool = []

        self._questions = [self._build_word_question(w, self.mode) for w in self._words]
        self._current_index = 0

        shown_ids = [w["id"] for w in self._words if w.get("id") is not None]
        self.db.increment_times_shown(shown_ids)

    def _build_mixed_questions(self, target_count: int) -> list[dict]:
        """Karışık ve Maraton modları için tüm türlerden tekrarsız sorular derler."""
        pool: list[dict] = []
        words = self.wm.get_quiz_words(self.difficulty, min(target_count, 50))
        self._distractor_pool = self.db.get_words(limit=180, prioritize_least_shown=False)
        for i, w in enumerate(words):
            sub_mode = "anlam" if i % 2 == 0 else "yazim"
            pool.append(self._build_word_question(w, sub_mode))

        for p in self.db.get_bitisik_words(limit=15):
            pool.append(self._build_bitisik_question(p))

        for cat in ("karsilik", "es_zit", "deyim"):
            all_cat = self.db.get_extra_questions(cat)
            for it in all_cat[:12]:
                pool.append(self._build_extra_question(it, all_cat))

        random.shuffle(pool)
        return pool[: min(target_count, len(pool))]

    def _build_word_question(self, word_data: dict, q_mode: str) -> dict:
        if q_mode == "yazim":
            result = self.wm.generate_spelling_options(word_data)
            return {
                "prompt": word_data.get("meaning", ""),
                "word": word_data.get("word", ""),
                "speak_text": word_data.get("word", ""),
                "word_type": word_data.get("word_type", ""),
                "origin": word_data.get("origin", ""),
                "options": result["options"],
                "correct_index": result["correct_index"],
                "correct_text": result["correct_spelling"],
                "word_data": word_data,
                "question_mode": "yazim",
            }

        wrong_meanings = self.wm.generate_wrong_meanings(
            word_data, self._distractor_pool, count=3
        )
        correct_meaning = word_data.get("meaning", "")
        options = [correct_meaning] + wrong_meanings
        random.shuffle(options)
        return {
            "prompt": word_data.get("word", ""),
            "word": word_data.get("word", ""),
            "speak_text": word_data.get("word", ""),
            "word_type": word_data.get("word_type", ""),
            "origin": word_data.get("origin", ""),
            "options": options,
            "correct_index": options.index(correct_meaning),
            "correct_text": correct_meaning,
            "word_data": word_data,
            "question_mode": "anlam",
        }

    def _build_bitisik_question(self, pair: dict) -> dict:
        correct = pair["correct"]
        wrong = pair["wrong"]
        options = [correct, wrong]
        random.shuffle(options)
        return {
            "prompt": pair.get("meaning", ""),
            "word": correct,
            "speak_text": correct,
            "word_type": "TDK Yazım Kuralı",
            "origin": "Bitişik / Ayrı Yazım",
            "options": options,
            "correct_index": options.index(correct),
            "correct_text": correct,
            "word_data": pair,
            "question_mode": "bitisik",
        }

    def _build_extra_question(self, item: dict, all_items: list[dict]) -> dict:
        correct = item["correct"]
        cat = item["category"]
        candidates = [x["correct"] for x in all_items if x["correct"] != correct]
        wrongs = random.sample(list(dict.fromkeys(candidates)), min(3, len(set(candidates))))
        options = [correct] + wrongs
        random.shuffle(options)
        speak = item["prompt"].split("(")[0].strip()
        return {
            "prompt": item["prompt"],
            "word": item["prompt"],
            "speak_text": speak,
            "word_type": "TDK Söz Varlığı",
            "origin": cat.replace("_", " / ").title(),
            "options": options,
            "correct_index": options.index(correct),
            "correct_text": correct,
            "word_data": item,
            "question_mode": cat,
        }

    # ------------------------------------------------------------------
    # Soru akışı ve değerlendirme
    # ------------------------------------------------------------------

    def get_current_question(self) -> dict | None:
        if self._finished or self._current_index < 0 or self._current_index >= len(self._questions):
            return None
        return self._questions[self._current_index]

    def total_questions(self) -> int:
        return len(self._questions)

    def current_number(self) -> int:
        return min(self._current_index + 1, len(self._questions))

    def submit_answer(self, selected_index: int, time_remaining: float = 0) -> dict:
        question = self.get_current_question()
        if question is None or self._current_index in self._answered_indices:
            return {
                "already_answered": True,
                "is_correct": False,
                "correct_index": -1,
                "bonus_message": None,
                "marathon_ended": False,
            }

        self._answered_indices.add(self._current_index)
        correct_index = question["correct_index"]
        is_correct = selected_index == correct_index

        if is_correct:
            self.se.add_correct(time_remaining=time_remaining)
            if self.mode == "yanlis_tekrar":
                self.db.remove_wrong_word(question["word"])
        else:
            self.se.add_wrong()
            if question["question_mode"] in ("anlam", "yazim"):
                self.db.record_wrong_word(question["word_data"])
            if self.mode == "maraton":
                self._finished = True

        given_text = (
            question["options"][selected_index]
            if 0 <= selected_index < len(question["options"])
            else "—"
        )

        self._questions_data.append({
            "word": question["word"],
            "word_data": question["word_data"],
            "question_mode": question["question_mode"],
            "options": question["options"],
            "correct_index": correct_index,
            "selected_index": selected_index,
            "correct_text": question["correct_text"],
            "given_text": given_text,
            "outcome": "correct" if is_correct else "wrong",
            "is_correct": is_correct,
            "skipped": False,
            "timed_out": False,
        })

        return {
            "already_answered": False,
            "is_correct": is_correct,
            "correct_index": correct_index,
            "bonus_message": self.se.get_bonus_message(),
            "marathon_ended": self.mode == "maraton" and not is_correct,
        }

    def submit_timeout(self) -> dict:
        question = self.get_current_question()
        if question is None or self._current_index in self._answered_indices:
            return {"correct_index": -1, "marathon_ended": False}

        self._answered_indices.add(self._current_index)
        self.se.add_wrong()
        if question["question_mode"] in ("anlam", "yazim"):
            self.db.record_wrong_word(question["word_data"])
        if self.mode == "maraton":
            self._finished = True

        correct_index = question["correct_index"]
        self._questions_data.append({
            "word": question["word"],
            "word_data": question["word_data"],
            "question_mode": question["question_mode"],
            "options": question["options"],
            "correct_index": correct_index,
            "selected_index": None,
            "correct_text": question["correct_text"],
            "given_text": "Süre doldu",
            "outcome": "wrong",
            "is_correct": False,
            "skipped": False,
            "timed_out": True,
        })

        return {
            "correct_index": correct_index,
            "marathon_ended": self.mode == "maraton",
        }

    def skip(self) -> dict:
        question = self.get_current_question()
        if question is None or self._current_index in self._answered_indices:
            return {"correct_index": -1}

        self._answered_indices.add(self._current_index)
        self.se.add_skipped()
        correct_index = question["correct_index"]

        self._questions_data.append({
            "word": question["word"],
            "word_data": question["word_data"],
            "question_mode": question["question_mode"],
            "options": question["options"],
            "correct_index": correct_index,
            "selected_index": None,
            "correct_text": question["correct_text"],
            "given_text": "Boş bırakıldı",
            "outcome": "skipped",
            "is_correct": False,
            "skipped": True,
            "timed_out": False,
        })

        return {"correct_index": correct_index}

    def next_question(self) -> bool:
        if self._finished:
            return False
        self._current_index += 1
        if self._current_index >= len(self._questions):
            self._finished = True
            return False
        return True

    def is_finished(self) -> bool:
        return self._finished

    def get_results(self) -> dict:
        summary = self.se.get_summary()
        total = len(self._questions_data) if self.mode == "maraton" else len(self._questions)
        correct = summary["correct"]
        accuracy = round((correct / total) * 100, 1) if total > 0 else 0.0
        return {
            "mode": self.mode,
            "difficulty": self.difficulty or "karisik",
            "total": total,
            "total_questions": total,
            "correct": correct,
            "wrong": summary["wrong"],
            "skipped": summary["skipped"],
            "score": summary["score"],
            "accuracy": accuracy,
            "longest_streak": summary["longest_streak"],
            "bonuses_earned": summary["bonuses_earned"],
            "timed_correct": summary["timed_correct"],
            "questions": list(self._questions_data),
        }

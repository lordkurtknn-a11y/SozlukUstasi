"""
SozlukUstasi - Veritabani Yoneticisi
SQLite tabanli kalici veri ve olceklenebilir (50.000+ kelime) kelime depolama islemleri.
"""

import csv
import gzip
import json
import logging
import os
import random
import sqlite3
from contextlib import contextmanager
from datetime import datetime

logger = logging.getLogger(__name__)

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sozluk.db")


class DatabaseManager:
    """SQLite veritabani yoneticisi."""

    def __init__(self, db_path: str = None):
        self.db_path = db_path or DB_PATH
        parent_dir = os.path.dirname(os.path.abspath(self.db_path))
        if parent_dir:
            os.makedirs(parent_dir, exist_ok=True)
        self.initialize_db()

    # ------------------------------------------------------------------
    # Baglanti yardimcisi
    # ------------------------------------------------------------------

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(self.db_path, timeout=15.0)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA synchronous=NORMAL")
            conn.execute("PRAGMA foreign_keys=ON")
            yield conn
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Baslangic ve Sema Guncelleme
    # ------------------------------------------------------------------

    def initialize_db(self):
        """Tablolari ve performans indekslerini olusturur."""
        try:
            with self._connect() as conn:
                cur = conn.cursor()

                cur.execute("""
                    CREATE TABLE IF NOT EXISTS words (
                        id               INTEGER PRIMARY KEY AUTOINCREMENT,
                        word             TEXT    NOT NULL UNIQUE,
                        meaning          TEXT    NOT NULL,
                        origin           TEXT    DEFAULT '',
                        word_type        TEXT    DEFAULT '',
                        example          TEXT    DEFAULT '',
                        synonyms         TEXT    DEFAULT '[]',
                        difficulty       TEXT    DEFAULT 'kolay'
                                                 CHECK(difficulty IN ('kolay','orta','zor')),
                        correct_spelling TEXT    NOT NULL,
                        wrong_spellings  TEXT    DEFAULT '[]',
                        times_shown      INTEGER DEFAULT 0
                    )
                """)

                # Mevcut veritabaninda times_shown yoksa guvenle ekle
                cols = {r["name"] for r in cur.execute("PRAGMA table_info(words)").fetchall()}
                if "times_shown" not in cols:
                    cur.execute("ALTER TABLE words ADD COLUMN times_shown INTEGER DEFAULT 0")

                # 50.000+ kelime olcegi icin indeksler
                cur.execute(
                    "CREATE INDEX IF NOT EXISTS idx_words_diff_shown ON words(difficulty, times_shown, id)"
                )
                cur.execute(
                    "CREATE INDEX IF NOT EXISTS idx_words_shown ON words(times_shown, id)"
                )

                cur.execute("""
                    CREATE TABLE IF NOT EXISTS game_sessions (
                        id               INTEGER PRIMARY KEY AUTOINCREMENT,
                        mode             TEXT    DEFAULT 'anlam',
                        difficulty       TEXT    DEFAULT 'kolay',
                        total_questions  INTEGER DEFAULT 0,
                        correct_answers  INTEGER DEFAULT 0,
                        wrong_answers    INTEGER DEFAULT 0,
                        skipped          INTEGER DEFAULT 0,
                        score            INTEGER DEFAULT 0,
                        accuracy         REAL    DEFAULT 0.0,
                        longest_streak   INTEGER DEFAULT 0,
                        played_at        TEXT    DEFAULT (datetime('now','localtime'))
                    )
                """)

                cur.execute("""
                    CREATE TABLE IF NOT EXISTS statistics (
                        id               INTEGER PRIMARY KEY DEFAULT 1,
                        total_games      INTEGER DEFAULT 0,
                        total_questions  INTEGER DEFAULT 0,
                        total_correct    INTEGER DEFAULT 0,
                        total_wrong      INTEGER DEFAULT 0,
                        highest_score    INTEGER DEFAULT 0,
                        highest_accuracy REAL    DEFAULT 0.0,
                        longest_streak   INTEGER DEFAULT 0
                    )
                """)

                cur.execute("""
                    CREATE TABLE IF NOT EXISTS achievements (
                        id             INTEGER PRIMARY KEY AUTOINCREMENT,
                        achievement_id TEXT    NOT NULL UNIQUE,
                        earned_at      TEXT    DEFAULT (datetime('now','localtime'))
                    )
                """)

                cur.execute("""
                    CREATE TABLE IF NOT EXISTS settings (
                        id            INTEGER PRIMARY KEY DEFAULT 1,
                        theme         TEXT    DEFAULT 'dark',
                        sound_enabled INTEGER DEFAULT 1,
                        question_time INTEGER DEFAULT 10
                    )
                """)

                cur.execute("""
                    CREATE TABLE IF NOT EXISTS bitisik_ayri (
                        id         INTEGER PRIMARY KEY AUTOINCREMENT,
                        correct    TEXT    NOT NULL UNIQUE,
                        wrong      TEXT    NOT NULL,
                        meaning    TEXT    NOT NULL,
                        difficulty TEXT    DEFAULT 'kolay'
                                           CHECK(difficulty IN ('kolay','orta','zor'))
                    )
                """)

                cur.execute("""
                    CREATE TABLE IF NOT EXISTS extra_questions (
                        id       INTEGER PRIMARY KEY AUTOINCREMENT,
                        category TEXT    NOT NULL,
                        prompt   TEXT    NOT NULL,
                        correct  TEXT    NOT NULL,
                        UNIQUE(category, prompt)
                    )
                """)

                cur.execute("""
                    CREATE TABLE IF NOT EXISTS wrong_words (
                        id            INTEGER PRIMARY KEY AUTOINCREMENT,
                        word          TEXT    NOT NULL UNIQUE,
                        meaning       TEXT    NOT NULL,
                        origin        TEXT    DEFAULT '',
                        word_type     TEXT    DEFAULT '',
                        wrong_count   INTEGER DEFAULT 1,
                        last_wrong_at TEXT    DEFAULT (datetime('now','localtime'))
                    )
                """)

                # Mevcut tablolarda player_name yoksa guvenle ekle
                gs_cols = {r["name"] for r in cur.execute("PRAGMA table_info(game_sessions)").fetchall()}
                if "player_name" not in gs_cols:
                    cur.execute("ALTER TABLE game_sessions ADD COLUMN player_name TEXT DEFAULT 'Oyuncu'")

                st_cols = {r["name"] for r in cur.execute("PRAGMA table_info(settings)").fetchall()}
                if "player_name" not in st_cols:
                    cur.execute("ALTER TABLE settings ADD COLUMN player_name TEXT DEFAULT 'Oyuncu'")

                cur.execute("INSERT OR IGNORE INTO statistics (id) VALUES (1)")
                cur.execute("INSERT OR IGNORE INTO settings   (id) VALUES (1)")
                conn.commit()
        except sqlite3.Error as exc:
            logger.error("Veritabani baslatma hatasi: %s", exc)
            raise

    # ------------------------------------------------------------------
    # Olceklenebilir Kelime Sorgulama (ORDER BY RANDOM() olmadan)
    # ------------------------------------------------------------------

    def get_words(
        self,
        difficulty: str = None,
        limit: int = None,
        exclude_ids: list = None,
        prioritize_least_shown: bool = True,
    ) -> list[dict]:
        """
        Buyuk kelime havuzlarinda (50.000+) sifir gecikme icin tam tablo
        ORDER BY RANDOM() yerine indeksli ID/times_shown taramasi + Python
        random.sample ile hizli ve dengeli rastgele secim yapar.
        """
        exclude_set = set(exclude_ids or [])
        params = []
        clauses = []

        if difficulty:
            clauses.append("difficulty = ?")
            params.append(difficulty)

        where = ("WHERE " + " AND ".join(clauses)) if clauses else ""

        try:
            with self._connect() as conn:
                if limit is None:
                    # Tum satirlar isteniyorsa bile guvenli tavan olmaksizin cek
                    rows = conn.execute(f"SELECT * FROM words {where}", params).fetchall()
                    result = [self._row_to_dict(r) for r in rows if r["id"] not in exclude_set]
                    random.shuffle(result)
                    return result

                # Sadece hafif (id, times_shown) ciftlerini cek
                id_rows = conn.execute(
                    f"SELECT id, times_shown FROM words {where}", params
                ).fetchall()

                if exclude_set:
                    id_rows = [r for r in id_rows if r["id"] not in exclude_set]

                if not id_rows:
                    return []

                target_count = min(int(limit), len(id_rows))

                if prioritize_least_shown:
                    # En az gosterilen katmanlardan baslayarak rastgele ornekle
                    tiers: dict[int, list[int]] = {}
                    for r in id_rows:
                        ts = r["times_shown"] or 0
                        tiers.setdefault(ts, []).append(r["id"])

                    selected_ids: list[int] = []
                    for ts in sorted(tiers.keys()):
                        tier_ids = tiers[ts]
                        needed = target_count - len(selected_ids)
                        if needed <= 0:
                            break
                        if len(tier_ids) <= needed:
                            random.shuffle(tier_ids)
                            selected_ids.extend(tier_ids)
                        else:
                            selected_ids.extend(random.sample(tier_ids, needed))
                            break
                else:
                    all_ids = [r["id"] for r in id_rows]
                    selected_ids = random.sample(all_ids, target_count)

                placeholders = ",".join("?" * len(selected_ids))
                rows = conn.execute(
                    f"SELECT * FROM words WHERE id IN ({placeholders})", selected_ids
                ).fetchall()

            row_map = {r["id"]: self._row_to_dict(r) for r in rows}
            # selected_ids sirasi en az gosterilen katman onceligini korur
            result = [row_map[wid] for wid in selected_ids if wid in row_map]
            return result
        except sqlite3.Error as exc:
            logger.error("Kelime sorgulama hatasi: %s", exc)
            return []

    def increment_times_shown(self, word_ids: list[int]):
        """Secilen kelimelerin gosterilme sayacini arttirir."""
        if not word_ids:
            return
        try:
            with self._connect() as conn:
                placeholders = ",".join("?" * len(word_ids))
                conn.execute(
                    f"UPDATE words SET times_shown = COALESCE(times_shown, 0) + 1 WHERE id IN ({placeholders})",
                    [int(wid) for wid in word_ids],
                )
                conn.commit()
        except sqlite3.Error as exc:
            logger.error("times_shown guncelleme hatasi: %s", exc)

    def import_bitisik_from_json(self, json_path: str) -> int:
        """Bitisik/Ayri yazilan kelime ciftlerini JSON dosyasindan yukler."""
        if not os.path.exists(json_path):
            return 0
        try:
            with open(json_path, encoding="utf-8") as f:
                items = json.load(f)
        except (OSError, json.JSONDecodeError) as exc:
            logger.error("Bitisik/Ayri JSON okuma hatasi: %s", exc)
            return 0

        batch = []
        for it in items:
            c = str(it.get("correct", "")).strip()
            w = str(it.get("wrong", "")).strip()
            m = str(it.get("meaning", "")).strip()
            d = str(it.get("difficulty", "kolay")).strip().lower()
            if c and w and m and c != w and d in ("kolay", "orta", "zor"):
                batch.append((c, w, m, d))
        if not batch:
            return 0
        try:
            with self._connect() as conn:
                conn.executemany("""
                    INSERT INTO bitisik_ayri (correct, wrong, meaning, difficulty)
                    VALUES (?,?,?,?)
                    ON CONFLICT(correct) DO UPDATE SET
                        wrong      = excluded.wrong,
                        meaning    = excluded.meaning,
                        difficulty = excluded.difficulty
                """, batch)
                conn.commit()
            return len(batch)
        except sqlite3.Error as exc:
            logger.error("Bitisik/Ayri aktarim hatasi: %s", exc)
            return 0

    def get_bitisik_words(self, difficulty: str = None, limit: int = None) -> list[dict]:
        """Bitisik/Ayri sorularini rastgele doner."""
        params = []
        where = ""
        if difficulty:
            where = "WHERE difficulty = ?"
            params.append(difficulty)
        try:
            with self._connect() as conn:
                rows = conn.execute(f"SELECT * FROM bitisik_ayri {where}", params).fetchall()
            items = [dict(r) for r in rows]
            random.shuffle(items)
            if limit:
                return items[: int(limit)]
            return items
        except sqlite3.Error as exc:
            logger.error("Bitisik/Ayri sorgu hatasi: %s", exc)
            return []

    def get_bitisik_count(self, difficulty: str = None) -> int:
        try:
            with self._connect() as conn:
                if difficulty:
                    row = conn.execute(
                        "SELECT COUNT(*) AS cnt FROM bitisik_ayri WHERE difficulty = ?", (difficulty,)
                    ).fetchone()
                else:
                    row = conn.execute("SELECT COUNT(*) AS cnt FROM bitisik_ayri").fetchone()
            return row["cnt"] if row else 0
        except sqlite3.Error:
            return 0

    # ------------------------------------------------------------------
    # Ekstra Kategoriler (Turkce Karsilik, Es/Zit Anlam, Deyim/Atasozu)
    # ------------------------------------------------------------------

    def import_extra_questions_from_json(self, json_path: str) -> int:
        if not os.path.exists(json_path):
            return 0
        try:
            with open(json_path, encoding="utf-8") as f:
                items = json.load(f)
        except (OSError, json.JSONDecodeError) as exc:
            logger.error("Extra questions JSON okuma hatasi: %s", exc)
            return 0

        batch = []
        for it in items:
            cat = str(it.get("category", "")).strip()
            p = str(it.get("prompt", "")).strip()
            c = str(it.get("correct", "")).strip()
            if cat and p and c:
                batch.append((cat, p, c))
        if not batch:
            return 0
        try:
            with self._connect() as conn:
                conn.executemany("""
                    INSERT INTO extra_questions (category, prompt, correct)
                    VALUES (?,?,?)
                    ON CONFLICT(category, prompt) DO UPDATE SET
                        correct = excluded.correct
                """, batch)
                conn.commit()
            return len(batch)
        except sqlite3.Error as exc:
            logger.error("Extra questions aktarim hatasi: %s", exc)
            return 0

    def get_extra_questions(self, category: str, limit: int = None) -> list[dict]:
        try:
            with self._connect() as conn:
                rows = conn.execute(
                    "SELECT * FROM extra_questions WHERE category = ?", (category,)
                ).fetchall()
            items = [dict(r) for r in rows]
            random.shuffle(items)
            return items[: int(limit)] if limit else items
        except sqlite3.Error as exc:
            logger.error("Extra questions sorgu hatasi: %s", exc)
            return []

    def get_extra_count(self, category: str) -> int:
        try:
            with self._connect() as conn:
                row = conn.execute(
                    "SELECT COUNT(*) AS cnt FROM extra_questions WHERE category = ?", (category,)
                ).fetchone()
            return row["cnt"] if row else 0
        except sqlite3.Error:
            return 0

    # ------------------------------------------------------------------
    # Yanlis Yapilan Kelimeler (Tekrar Defteri)
    # ------------------------------------------------------------------

    def record_wrong_word(self, word_data: dict):
        word = str(word_data.get("word", "")).strip()
        meaning = str(word_data.get("meaning", "")).strip()
        if not word or not meaning:
            return
        try:
            with self._connect() as conn:
                conn.execute("""
                    INSERT INTO wrong_words (word, meaning, origin, word_type, wrong_count, last_wrong_at)
                    VALUES (?,?,?,?,1,datetime('now','localtime'))
                    ON CONFLICT(word) DO UPDATE SET
                        wrong_count   = wrong_words.wrong_count + 1,
                        last_wrong_at = datetime('now','localtime')
                """, (
                    word,
                    meaning,
                    str(word_data.get("origin", "")).strip(),
                    str(word_data.get("word_type", "")).strip(),
                ))
                conn.commit()
        except sqlite3.Error as exc:
            logger.error("Yanlis kelime kayit hatasi: %s", exc)

    def remove_wrong_word(self, word: str):
        try:
            with self._connect() as conn:
                conn.execute("DELETE FROM wrong_words WHERE word = ?", (str(word).strip(),))
                conn.commit()
        except sqlite3.Error:
            pass

    def get_wrong_words(self, limit: int = None) -> list[dict]:
        try:
            with self._connect() as conn:
                rows = conn.execute(
                    "SELECT * FROM wrong_words ORDER BY wrong_count DESC, last_wrong_at DESC"
                ).fetchall()
            items = []
            for r in rows:
                d = dict(r)
                d["correct_spelling"] = d["word"]
                d["wrong_spellings"] = []
                d["difficulty"] = "orta"
                items.append(d)
            random.shuffle(items)
            return items[: int(limit)] if limit else items
        except sqlite3.Error:
            return []

    def get_wrong_words_count(self) -> int:
        try:
            with self._connect() as conn:
                row = conn.execute("SELECT COUNT(*) AS cnt FROM wrong_words").fetchone()
            return row["cnt"] if row else 0
        except sqlite3.Error:
            return 0

    def get_word_count(self, difficulty: str = None) -> int:
        """Kelime sayisini doner."""
        try:
            with self._connect() as conn:
                if difficulty:
                    row = conn.execute(
                        "SELECT COUNT(*) AS cnt FROM words WHERE difficulty = ?", (difficulty,)
                    ).fetchone()
                else:
                    row = conn.execute("SELECT COUNT(*) AS cnt FROM words").fetchone()
            return row["cnt"] if row else 0
        except sqlite3.Error as exc:
            logger.error("Kelime sayisi sorgulama hatasi: %s", exc)
            return 0

    # ------------------------------------------------------------------
    # Toplu JSON / GZIP JSON / CSV Kelime Ice Aktarma
    # ------------------------------------------------------------------

    def import_words_from_json(self, json_path: str, update_existing: bool = True) -> int:
        """
        .json veya .json.gz dosyasindan kelimeleri tek transaction icinde topluca aktarir.
        50.000+ kelimeyi birkac yuz milisaniyede yukler.
        """
        if not os.path.exists(json_path):
            logger.error("Kelime JSON dosyasi bulunamadi: %s", json_path)
            return 0

        try:
            if str(json_path).lower().endswith(".gz"):
                with gzip.open(json_path, "rt", encoding="utf-8") as f:
                    data = json.load(f)
            else:
                with open(json_path, encoding="utf-8") as f:
                    data = json.load(f)
        except (OSError, json.JSONDecodeError) as exc:
            logger.error("JSON okuma hatasi (%s): %s", json_path, exc)
            return 0

        words = data if isinstance(data, list) else data.get("words", [])
        return self._bulk_insert_words(words, update_existing=update_existing)

    def import_words_from_csv(self, csv_path: str, update_existing: bool = False) -> int:
        """
        UTF-8 CSV dosyasindan kelimeleri iceri aktarir.
        Beklenen sutunlar: word, meaning (opsiyonel: origin, word_type, example, synonyms, difficulty).
        """
        if not os.path.exists(csv_path):
            logger.error("CSV dosyasi bulunamadi: %s", csv_path)
            return 0

        rows = []
        try:
            with open(csv_path, encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f)
                for r in reader:
                    syn_raw = (r.get("synonyms") or "").strip()
                    synonyms = [s.strip() for s in syn_raw.split(";") if s.strip()] if syn_raw else []
                    rows.append({
                        "word": r.get("word", ""),
                        "meaning": r.get("meaning", ""),
                        "origin": r.get("origin", ""),
                        "word_type": r.get("word_type", ""),
                        "example": r.get("example", ""),
                        "synonyms": synonyms,
                        "difficulty": r.get("difficulty", "orta") or "orta",
                    })
        except (OSError, csv.Error) as exc:
            logger.error("CSV okuma hatasi (%s): %s", csv_path, exc)
            return 0

        return self._bulk_insert_words(rows, update_existing=update_existing)

    def _bulk_insert_words(self, words: list[dict], update_existing: bool = True) -> int:
        """Hazirlanan kelime listesini tek SQLite transaction'da toplu ekler."""
        batch = []
        for w in words:
            word_text = str(w.get("word", "")).strip()
            meaning = str(w.get("meaning", "")).strip()
            correct_spelling = str(w.get("correct_spelling") or word_text).strip()
            difficulty = str(w.get("difficulty", "orta")).strip().lower()
            if difficulty not in ("kolay", "orta", "zor"):
                difficulty = "orta"

            wrong_spellings = [
                str(x).strip()
                for x in (w.get("wrong_spellings") or [])
                if str(x).strip() and str(x).strip() != correct_spelling
            ]
            if not word_text or not meaning or not correct_spelling:
                continue

            synonyms = w.get("synonyms") or []
            if isinstance(synonyms, str):
                synonyms = [s.strip() for s in synonyms.split(",") if s.strip()]

            batch.append((
                word_text,
                meaning,
                str(w.get("origin", "")).strip(),
                str(w.get("word_type", "")).strip(),
                str(w.get("example", "")).strip(),
                json.dumps(synonyms, ensure_ascii=False),
                difficulty,
                correct_spelling,
                json.dumps(wrong_spellings, ensure_ascii=False),
            ))

        if not batch:
            return 0

        try:
            with self._connect() as conn:
                if update_existing:
                    sql = """
                        INSERT INTO words
                            (word, meaning, origin, word_type, example,
                             synonyms, difficulty, correct_spelling, wrong_spellings)
                        VALUES (?,?,?,?,?,?,?,?,?)
                        ON CONFLICT(word) DO UPDATE SET
                            meaning          = excluded.meaning,
                            origin           = excluded.origin,
                            word_type        = excluded.word_type,
                            example          = excluded.example,
                            synonyms         = excluded.synonyms,
                            difficulty       = excluded.difficulty,
                            correct_spelling = excluded.correct_spelling,
                            wrong_spellings  = excluded.wrong_spellings
                    """
                else:
                    sql = """
                        INSERT OR IGNORE INTO words
                            (word, meaning, origin, word_type, example,
                             synonyms, difficulty, correct_spelling, wrong_spellings)
                        VALUES (?,?,?,?,?,?,?,?,?)
                    """
                conn.executemany(sql, batch)
                conn.commit()
            return len(batch)
        except sqlite3.Error as exc:
            logger.error("Toplu kelime aktarim hatasi: %s", exc)
            return 0

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict:
        d = dict(row)
        try:
            d["synonyms"] = json.loads(d.get("synonyms") or "[]")
        except json.JSONDecodeError:
            d["synonyms"] = []
        try:
            d["wrong_spellings"] = json.loads(d.get("wrong_spellings") or "[]")
        except json.JSONDecodeError:
            d["wrong_spellings"] = []
        return d

    # ------------------------------------------------------------------
    # Oyun oturumu
    # ------------------------------------------------------------------

    def save_game_session(self, session_data: dict) -> int:
        try:
            with self._connect() as conn:
                cur = conn.execute("""
                    INSERT INTO game_sessions
                        (player_name, mode, difficulty, total_questions, correct_answers,
                         wrong_answers, skipped, score, accuracy, longest_streak, played_at)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?)
                """, (
                    str(session_data.get("player_name", "Oyuncu")).strip() or "Oyuncu",
                    session_data.get("mode", "anlam"),
                    session_data.get("difficulty", "karisik"),
                    int(session_data.get("total_questions", 0)),
                    int(session_data.get("correct_answers", 0)),
                    int(session_data.get("wrong_answers", 0)),
                    int(session_data.get("skipped", 0)),
                    int(session_data.get("score", 0)),
                    float(session_data.get("accuracy", 0.0)),
                    int(session_data.get("longest_streak", 0)),
                    session_data.get("played_at", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
                ))
                conn.commit()
                return cur.lastrowid
        except sqlite3.Error as exc:
            logger.error("Oyun oturumu kaydetme hatasi: %s", exc)
            return -1

    def get_leaderboard(self, limit: int = 15) -> list[dict]:
        """Oyunculara ve en yuksek skorlara gore liderlik tablosunu doner."""
        try:
            with self._connect() as conn:
                rows = conn.execute("""
                    SELECT
                        COALESCE(NULLIF(TRIM(player_name), ''), 'Oyuncu') AS player_name,
                        COUNT(*) AS total_games,
                        MAX(score) AS best_score,
                        ROUND(MAX(accuracy), 1) AS best_accuracy,
                        MAX(longest_streak) AS best_streak,
                        SUM(correct_answers) AS total_correct
                    FROM game_sessions
                    GROUP BY COALESCE(NULLIF(TRIM(player_name), ''), 'Oyuncu')
                    ORDER BY best_score DESC, best_accuracy DESC, total_correct DESC
                    LIMIT ?
                """, (int(limit),)).fetchall()
            return [dict(r) for r in rows]
        except sqlite3.Error as exc:
            logger.error("Liderlik tablosu hatasi: %s", exc)
            return []

    def get_game_history(self, limit: int = 50) -> list[dict]:
        try:
            with self._connect() as conn:
                rows = conn.execute(
                    "SELECT * FROM game_sessions ORDER BY played_at DESC, id DESC LIMIT ?",
                    (int(limit),),
                ).fetchall()
            return [dict(r) for r in rows]
        except sqlite3.Error as exc:
            logger.error("Oyun gecmisi sorgulama hatasi: %s", exc)
            return []

    def get_mode_statistics(self) -> dict[str, dict]:
        result = {}
        try:
            with self._connect() as conn:
                rows = conn.execute("""
                    SELECT
                        mode,
                        COUNT(*) AS games,
                        COALESCE(SUM(total_questions), 0) AS total_q,
                        COALESCE(SUM(correct_answers), 0) AS total_c,
                        COALESCE(AVG(accuracy), 0.0) AS avg_acc,
                        COALESCE(MAX(score), 0) AS best_score
                    FROM game_sessions
                    GROUP BY mode
                """).fetchall()
            for r in rows:
                d = dict(r)
                total_q = d["total_q"] or 0
                total_c = d["total_c"] or 0
                d["accuracy"] = round((total_c / total_q) * 100, 1) if total_q > 0 else 0.0
                result[d["mode"]] = d
        except sqlite3.Error as exc:
            logger.error("Mod istatistikleri hatasi: %s", exc)
        return result

    # ------------------------------------------------------------------
    # Istatistikler
    # ------------------------------------------------------------------

    def update_statistics(self, session_data: dict):
        try:
            with self._connect() as conn:
                row = conn.execute("SELECT * FROM statistics WHERE id=1").fetchone()
                if not row:
                    conn.execute("INSERT OR IGNORE INTO statistics (id) VALUES (1)")
                    conn.commit()
                    row = conn.execute("SELECT * FROM statistics WHERE id=1").fetchone()

                new_total_games    = row["total_games"] + 1
                new_total_q        = row["total_questions"] + int(session_data.get("total_questions", 0))
                new_total_correct  = row["total_correct"] + int(session_data.get("correct_answers", 0))
                new_total_wrong    = row["total_wrong"] + int(session_data.get("wrong_answers", 0))
                new_high_score     = max(row["highest_score"], int(session_data.get("score", 0)))
                new_high_accuracy  = max(row["highest_accuracy"], float(session_data.get("accuracy", 0.0)))
                new_longest_streak = max(row["longest_streak"], int(session_data.get("longest_streak", 0)))

                conn.execute("""
                    UPDATE statistics SET
                        total_games      = ?,
                        total_questions  = ?,
                        total_correct    = ?,
                        total_wrong      = ?,
                        highest_score    = ?,
                        highest_accuracy = ?,
                        longest_streak   = ?
                    WHERE id = 1
                """, (
                    new_total_games, new_total_q, new_total_correct, new_total_wrong,
                    new_high_score, new_high_accuracy, new_longest_streak,
                ))
                conn.commit()
        except sqlite3.Error as exc:
            logger.error("Istatistik guncelleme hatasi: %s", exc)

    def get_statistics(self) -> dict:
        try:
            with self._connect() as conn:
                row = conn.execute("SELECT * FROM statistics WHERE id=1").fetchone()
            return dict(row) if row else {}
        except sqlite3.Error as exc:
            logger.error("Istatistik okuma hatasi: %s", exc)
            return {}

    def reset_statistics(self):
        try:
            with self._connect() as conn:
                conn.execute("DELETE FROM game_sessions")
                conn.execute("""
                    UPDATE statistics SET
                        total_games=0, total_questions=0, total_correct=0,
                        total_wrong=0, highest_score=0, highest_accuracy=0.0,
                        longest_streak=0
                    WHERE id=1
                """)
                conn.execute("DELETE FROM achievements")
                conn.execute("DELETE FROM wrong_words")
                conn.execute("UPDATE words SET times_shown = 0")
                conn.commit()
        except sqlite3.Error as exc:
            logger.error("Istatistik sifirlama hatasi: %s", exc)
            raise

    # ------------------------------------------------------------------
    # Basarilar
    # ------------------------------------------------------------------

    def get_achievements(self) -> list[dict]:
        try:
            with self._connect() as conn:
                rows = conn.execute(
                    "SELECT * FROM achievements ORDER BY earned_at DESC"
                ).fetchall()
            return [dict(r) for r in rows]
        except sqlite3.Error as exc:
            logger.error("Basarilari okuma hatasi: %s", exc)
            return []

    def add_achievement(self, achievement_id: str) -> bool:
        try:
            with self._connect() as conn:
                existing = conn.execute(
                    "SELECT id FROM achievements WHERE achievement_id=?", (achievement_id,)
                ).fetchone()
                if existing:
                    return False
                conn.execute(
                    "INSERT INTO achievements (achievement_id) VALUES (?)", (achievement_id,)
                )
                conn.commit()
            return True
        except sqlite3.Error as exc:
            logger.error("Basari ekleme hatasi (%s): %s", achievement_id, exc)
            return False

    # ------------------------------------------------------------------
    # Ayarlar
    # ------------------------------------------------------------------

    def get_settings(self) -> dict:
        default = {"theme": "dark", "sound_enabled": 1, "question_time": 10, "player_name": "Oyuncu"}
        try:
            with self._connect() as conn:
                row = conn.execute("SELECT * FROM settings WHERE id=1").fetchone()
            return dict(row) if row else default
        except sqlite3.Error as exc:
            logger.error("Ayarlari okuma hatasi: %s", exc)
            return default

    def save_settings(self, settings_dict: dict):
        allowed = {"theme", "sound_enabled", "question_time", "player_name"}
        filtered = {k: v for k, v in settings_dict.items() if k in allowed}
        if not filtered:
            return
        set_clause = ", ".join(f"{k}=?" for k in filtered)
        values = list(filtered.values())
        try:
            with self._connect() as conn:
                conn.execute(f"UPDATE settings SET {set_clause} WHERE id=1", values)
                conn.commit()
        except sqlite3.Error as exc:
            logger.error("Ayarlari kaydetme hatasi: %s", exc)

#!/usr/bin/env python3
"""Fills a folder with databases of made-up data, dated around today, for the online
demo (api/index.py) and the README's screenshots.

    python demo/seed.py FOLDER     (FOLDER must not already hold databases)
"""

import json
import random
import sqlite3
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FEATURES = ("chinese", "workouts", "finance", "work", "quotes", "thoughts", "planner")
MENU = ["home", "finance", "workouts", "work", "chinese", "thoughts", "quotes", "planner"]
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")

WORDS = [("你好", "nǐ hǎo", "hello", 1), ("谢谢", "xièxie", "thank you", 1), ("学习", "xuéxí", "to study", 1), ("朋友", "péngyou", "friend", 1),
         ("喜欢", "xǐhuan", "to like", 1), ("天气", "tiānqì", "weather", 1), ("咖啡", "kāfēi", "coffee", 2), ("运动", "yùndòng", "exercise", 2),
         ("考试", "kǎoshì", "exam", 2), ("旅游", "lǚyóu", "to travel", 2), ("便宜", "piányi", "cheap", 2), ("觉得", "juéde", "to feel, to think", 2),
         ("图书馆", "túshūguǎn", "library", 3), ("环境", "huánjìng", "environment", 3), ("习惯", "xíguàn", "habit", 3), ("决定", "juédìng", "to decide", 3),
         ("锻炼", "duànliàn", "to work out", 3), ("清楚", "qīngchu", "clear", 3)]

QUOTES = [("The unexamined life is not worth living.", "Socrates", "life"),
          ("We suffer more often in imagination than in reality.", "Seneca", "life"),
          ("Well begun is half done.", "Aristotle", "productivity"),
          ("I have no special talents. I am only passionately curious.", "Albert Einstein", "productivity"),
          ("The only way to have a friend is to be one.", "Ralph Waldo Emerson", "society"),
          ("Nothing in life is to be feared, it is only to be understood.", "Marie Curie", "life")]

THOUGHTS = [("Spacing beats cramming", "Ten words a day for a week sticks better than seventy on Sunday.", "study"),
            ("Two minute rule", "If it takes less than two minutes, do it now.", "productivity"),
            ("Warm ups", "Five easy minutes first, and the first working set stops feeling awful.", "gym"),
            ("Names for things", "A good variable name saves writing the comment.", "code")]

PLANS = [("Push", "pi:barbell", [("Bench press", 3, "8", 30), ("Overhead press", 3, "8", 20), ("Dips", 3, "10", None)]),
         ("Pull", "pi:dumbbell", [("Pull up", 3, "6", None), ("Barbell row", 3, "8", 30), ("Curl", 3, "12", 8)]),
         ("Legs", "pi:legs", [("Squat", 3, "8", 50), ("Romanian deadlift", 3, "8", 40), ("Calf raise", 3, "15", 20)])]


def open_db(folder, name):
    conn = sqlite3.connect(folder / f"{name}.db")
    conn.executescript((ROOT / "schema" / f"{name}.sql").read_text())
    return conn


def chinese(conn, today, rng):
    for i, (character, pinyin, english, hsk) in enumerate(WORDS):
        status = "learnt" if i % 3 == 0 else "to revise" if i % 3 == 1 else "to learn"
        studied = (today - timedelta(days=rng.randint(0, 5) if status == "learnt" else 9)).isoformat() if status != "to learn" else None
        word = conn.execute("INSERT INTO words (character, pinyin, english, hsk, status, last_studied, date_added) VALUES (?, ?, ?, ?, ?, ?, ?)",
                            [character, pinyin, english, hsk, status, studied, (today - timedelta(days=40 - i)).isoformat()]).lastrowid
        if studied:
            conn.execute("INSERT INTO study_log (word_id, date, from_status, to_status) VALUES (?, ?, 'to learn', 'learnt')", [word, studied])


def workouts(conn, today, rng):
    ids = {}
    for name, icon, exercises in PLANS:
        ids[name] = conn.execute("INSERT INTO plans (name, icon) VALUES (?, ?)", [name, icon]).lastrowid
        for i, (exercise, sets, reps, weight) in enumerate(exercises):
            conn.execute("INSERT OR IGNORE INTO exercises (name) VALUES (?)", [exercise])
            conn.execute("INSERT INTO plan_exercises (plan_id, position, exercise, sets, reps, weight) VALUES (?, ?, ?, ?, ?, ?)",
                         [ids[name], i, exercise, sets, reps, weight])
    week = {"mon": "Push", "wed": "Pull", "fri": "Legs"}
    for day, plan in week.items():
        conn.execute("INSERT INTO plan_schedule (day, plan_id) VALUES (?, ?)", [day, ids[plan]])
    run = 1
    for back in range(75, -1, -1):
        day = today - timedelta(days=back)
        plan = week.get(DAYS[day.weekday()])
        if plan and back and (back < 20 or rng.random() > 0.15):
            for exercise, sets, reps, weight in next(p[2] for p in PLANS if p[0] == plan):
                for _ in range(sets):
                    heavier = (75 - back) // 25 * 2.5 if weight else 0
                    conn.execute("INSERT INTO sets (date, exercise, reps, weight) VALUES (?, ?, ?, ?)",
                                 [day.isoformat(), exercise, int(reps) - rng.randint(0, 1), (weight or 0) + heavier])
        if day.weekday() in (1, 5) and (back < 20 or rng.random() > 0.25):
            km = rng.uniform(3, 7)
            moving = int(km * rng.uniform(360, 420))
            conn.execute("""INSERT INTO strava_activities (id, name, sport, start, distance, moving_time, elapsed_time)
                            VALUES (?, ?, 'Run', ?, ?, ?, ?)""",
                         [run, "Morning run", f"{day.isoformat()} 07:30:00", km * 1000, moving, moving + 90])
            run += 1


def finance(conn, today, rng):
    for name, daily, monthly in (("Food", 1, 0), ("Transport", 1, 0), ("Rent", 0, 1), ("Phone", 0, 1), ("Fun", 0, 1)):
        conn.execute("INSERT OR REPLACE INTO categories (name, daily, monthly) VALUES (?, ?, ?)", [name, daily, monthly])
    for i, (period, category, amount) in enumerate((("daily", "Food", 30), ("daily", "Transport", 12), ("monthly", "Rent", 650),
                                                    ("monthly", "Phone", 40), ("monthly", "Fun", 200))):
        conn.execute("INSERT INTO budget (period, position, category, amount) VALUES (?, ?, ?, ?)", [period, i, category, amount])

    def spend(day, category, amount, notes=""):
        conn.execute("INSERT INTO expenses (date, category, amount, notes) VALUES (?, ?, ?, ?)",
                     [day.isoformat(), category, round(amount, 2), notes])

    for back in range(150, -1, -1):
        day = today - timedelta(days=back)
        spend(day, "Food", rng.uniform(8, 16), rng.choice(["nasi lemak", "lunch", "noodles", "coffee"]))
        if back and rng.random() > 0.4:
            spend(day, "Food", rng.uniform(6, 18), "dinner")
        if day.weekday() < 5 and back:
            spend(day, "Transport", rng.uniform(3, 9), "train")
        if day.weekday() == 5:
            spend(day, "Fun", rng.uniform(25, 60), rng.choice(["movie", "climbing gym", "bookshop"]))
        if day.day == 1:
            spend(day, "Rent", 650)
            spend(day, "Phone", 38)
    for account, start, step in (("Savings", 3200, 280), ("Wallet", 300, 15)):
        conn.execute("INSERT OR IGNORE INTO accounts (name) VALUES (?)", [account])
        for m in range(6):
            conn.execute("INSERT INTO balances (date, account, balance) VALUES (?, ?, ?)",
                         [(today - timedelta(days=(5 - m) * 30)).isoformat(), account, round(start + step * m + rng.uniform(-60, 60), 2)])
    conn.execute("INSERT OR REPLACE INTO tickers (ticker, symbol, currency, name) VALUES ('VWRA', 'VWRA.L', 'USD', 'World index fund')")
    price, rate = 128.0, 4.3
    for back in range(400, -1, -1):
        day = today - timedelta(days=back)
        if day.weekday() > 4:
            continue
        price *= 1 + rng.uniform(-0.008, 0.0095)
        rate *= 1 + rng.uniform(-0.002, 0.0019)
        conn.execute("INSERT INTO prices (ticker, date, close) VALUES ('VWRA', ?, ?)", [day.isoformat(), round(price, 2)])
        conn.execute("INSERT INTO prices (ticker, date, close) VALUES ('USD/MYR', ?, ?)", [day.isoformat(), round(rate, 4)])
        if back % 61 == 0 or back in (300, 237, 174, 111, 48):
            conn.execute("INSERT INTO conversions (date, myr, currency, amount, fee) VALUES (?, ?, 'USD', ?, 4)",
                         [day.isoformat(), 600, round(596 / rate, 2)])
            conn.execute("INSERT INTO trades (date, ticker, shares, price, commission) VALUES (?, 'VWRA', ?, ?, 0.35)",
                         [day.isoformat(), round(596 / rate / price, 4), round(price, 2)])
    conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('prices_auto', 'off')")


def quotes(conn, today, rng):
    conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('zenquotes_percent', '0')")
    for i, (text, author, tag) in enumerate(QUOTES):
        quote = conn.execute("INSERT INTO quotes (text, author, added) VALUES (?, ?, ?)",
                             [text, author, (today - timedelta(days=i * 9)).isoformat()]).lastrowid
        conn.execute("INSERT OR IGNORE INTO tags (name) VALUES (?)", [tag])
        conn.execute("INSERT INTO quote_tags (quote_id, tag) VALUES (?, ?)", [quote, tag])


def thoughts(conn, today, rng):
    for i, (title, text, tag) in enumerate(THOUGHTS):
        thought = conn.execute("INSERT INTO thoughts (title, text, added) VALUES (?, ?, ?)",
                               [title, text, (today - timedelta(days=i * 5)).isoformat()]).lastrowid
        conn.execute("INSERT OR IGNORE INTO tags (name) VALUES (?)", [tag])
        conn.execute("INSERT INTO thought_tags (thought_id, tag) VALUES (?, ?)", [thought, tag])


def seed(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    if any(folder.glob("*.db")):
        raise SystemExit(f"{folder} already has databases; give an empty folder.")
    today, rng = date.today(), random.Random(7)
    (folder / "features").write_text("\n".join(FEATURES) + "\n")
    (folder / "settings.json").write_text(json.dumps({"order": MENU}) + "\n")
    open_db(folder, "work").close()
    for fill in (chinese, workouts, finance, quotes, thoughts):
        conn = open_db(folder, fill.__name__)
        with conn:
            fill(conn, today, rng)
        conn.close()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    seed(sys.argv[1])

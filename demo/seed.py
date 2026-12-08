#!/usr/bin/env python3
"""Fills a folder with databases of made-up data, dated around today, for the online
demo (api/index.py) and the README's screenshots.

    python demo/seed.py FOLDER     (FOLDER must not already hold databases)
"""

import hashlib
import json
import random
import sqlite3
import struct
import sys
import zlib
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FEATURES = ("chinese", "workouts", "finance", "work", "quotes", "thoughts", "inspo", "planner")
MENU = ["home", "finance", "workouts", "work", "inspo", "chinese", "thoughts", "quotes", "planner"]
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

# Inspo's pictures are drawn here, so the repo carries no image files: (words, board, how to draw)
PINS = [("dusk over the hills", "pixel art", "hills"),
        ("night sky study", "pixel art", "moon"),
        ("", "pixel art", "potion"),
        ("sidebar + cards", "ui", "layout"),
        ("palette for a reading app", "ui", "swatches")]
NOTES = [("Big margins, one accent colour, nothing blinking.", "ui"),
         ("Sprites read better with a dark outline.", "pixel art"),
         ("Stand tall: ribs down, chin back.", "body")]


def png(grid, scale=10):
    """A PNG from rows of (r, g, b), each cell drawn as a scale x scale square"""
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    lines = b"".join((b"\0" + b"".join(bytes(cell) * scale for cell in row)) * scale for row in grid)
    head = struct.pack(">IIBBBBB", len(grid[0]) * scale, len(grid) * scale, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(lines, 9)) + chunk(b"IEND", b"")


def picture(kind, rng):
    night, dusk, mauve, pink, peach, cream, green, dark = ((20, 17, 15), (59, 47, 73), (122, 84, 128), (192, 112, 130),
                                                           (216, 138, 82), (227, 194, 126), (105, 128, 90), (42, 33, 29))
    width, height = {"hills": (48, 60), "moon": (48, 36), "potion": (32, 32), "layout": (48, 32), "swatches": (40, 50)}[kind]
    grid = [[night] * width for _ in range(height)]

    def box(x, y, w, h, colour):
        for row in range(max(y, 0), min(y + h, height)):
            for column in range(max(x, 0), min(x + w, width)):
                grid[row][column] = colour

    def disc(cx, cy, r, colour):
        for row in range(cy - r, cy + r + 1):
            half = int((r * r + r - (row - cy) ** 2) ** 0.5)
            box(cx - half, row, 2 * half + 1, 1, colour)

    if kind == "hills":
        for i, colour in enumerate((dusk, mauve, pink, peach)):
            box(0, i * 10, width, 10, colour)
        disc(31, 31, 8, cream)
        for base, step, colour in ((34, 3, green), (42, 2, dark), (51, 4, night)):
            y = base
            for x in range(width):
                if x % step == 0:
                    y = min(max(y + rng.choice((-2, -1, 1, 2)), base - 5), base + 5)
                box(x, y, 1, height - y, colour)
    elif kind == "moon":
        for _ in range(60):
            box(rng.randrange(width), rng.randrange(height), 1, 1, rng.choice((cream, mauve, pink)))
        disc(31, 14, 9, cream)
        disc(27, 11, 8, night)
        box(0, 30, width, 6, dark)
        for x in (5, 11, 40):
            for i in range(6):
                box(x - i, 20 + i * 2, 2 * i + 1, 2, green)
    elif kind == "potion":
        box(12, 4, 8, 3, peach)
        box(13, 7, 6, 8, cream)
        disc(15, 20, 9, cream)
        box(14, 8, 4, 8, dusk)
        disc(15, 20, 7, dusk)
        for row in range(19, 28):
            for column in range(width):
                if grid[row][column] == dusk:
                    grid[row][column] = pink
        box(11, 16, 2, 4, cream)
    elif kind == "layout":
        box(2, 2, 10, 28, dark)
        for y in range(5, 20, 4):
            box(4, y, 6, 2, mauve if y == 5 else dusk)
        box(14, 2, 32, 7, dark)
        box(16, 4, 12, 3, cream)
        for x in (14, 25, 36):
            box(x, 11, 10, 19, dark)
            box(x + 2, 13, 6, 6, {14: peach, 25: pink, 36: green}[x])
            box(x + 2, 22, 6, 1, dusk)
            box(x + 2, 25, 4, 1, dusk)
    else:
        for i, colour in enumerate((dusk, mauve, pink, peach, cream, green)):
            box(3, 3 + i * 8, width - 6, 6, colour)
    return png(grid)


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
    # A plan called "Run" is done by a Strava run, so it needs no logged sets
    runs = conn.execute("INSERT INTO plans (name, icon) VALUES ('Run', 'pi:running-shoe')").lastrowid
    conn.executemany("INSERT INTO plan_schedule (day, plan_id) VALUES (?, ?)", [("tue", runs), ("sat", runs)])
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


def inspo(conn, today, rng):
    files = conn.execute("PRAGMA database_list").fetchone()[2]
    pictures = Path(files).parent / "inspo"
    pictures.mkdir(exist_ok=True)
    pins = []
    for words, board, kind in PINS:
        data = picture(kind, rng)
        name = hashlib.sha256(data).hexdigest()[:24] + ".png"
        (pictures / name).write_bytes(data)
        pins.append((name, words, board))
    pins += [("", words, board) for words, board in NOTES]
    for i, (name, words, board) in enumerate(pins):
        pin = conn.execute("INSERT INTO items (file, text, added) VALUES (?, ?, ?)",
                           [name, words, (today - timedelta(days=i * 3)).isoformat()]).lastrowid
        conn.execute("INSERT INTO item_tags (item_id, tag) VALUES (?, ?)", [pin, board])
    conn.executemany("INSERT INTO board_order (name, position) VALUES (?, ?)", [("pixel art", 0), ("ui", 1), ("body", 2)])


def seed(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    if any(folder.glob("*.db")):
        raise SystemExit(f"{folder} already has databases; give an empty folder.")
    today, rng = date.today(), random.Random(7)
    (folder / "features").write_text("\n".join(FEATURES) + "\n")
    (folder / "settings.json").write_text(json.dumps({"order": MENU, "clock_font": "cozette"}) + "\n")
    open_db(folder, "work").close()
    for fill in (chinese, workouts, finance, quotes, thoughts, inspo):
        conn = open_db(folder, fill.__name__)
        with conn:
            fill(conn, today, rng)
        conn.close()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    seed(sys.argv[1])

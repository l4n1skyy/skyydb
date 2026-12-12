# ⛈️ skyydb

A small local web app for personal trackers, each a SQLite database, fully local and runs on your own computer at http://127.0.0.1:8001. Last time I used google sheets, but don't really feel comfortable having allat online yknow.

Choose what you like, leave what you dont 😛 also p.s. lowkey vibecoded but still useful la

ALSO! fun fact, lots of scraping and apis yummmm. Scrapes sunway elearn/outlook email, and strava. Api connection with wise and ibkr for investments. ZenQuotes api for cool quotes and stuff. And it talks to Obsidian: jot expenses in your daily notes, and your workout plans get copied into a note.

**Try it:** [skyydb.vercel.app](https://skyydb.vercel.app) (made-up data, nothing you change is saved; the shiny button top right changes the theme).

<div align="center">
  <h4>Built with ❤️ by <b>l4n1skyy</b></h4>
</div>

## Table of contents

- [What's in it](#whats-in-it)
- [Install](#install)
  - [1. Requirements](#1-requirements)
  - [2. Datasette](#2-datasette)
  - [3. skyydb](#3-skyydb)
- [Choose your features](#choose-your-features)
- [Run it](#run-it)
- [Settings](#settings)
- [Strava](#strava)
- [eLearn and Outlook](#elearn-and-outlook)
- [Todoist](#todoist)
- [Planner](#planner)
- [Calendar and Todoist windows](#calendar-and-todoist-windows)
- [Expenses from Obsidian](#expenses-from-obsidian)
- [Plans in Obsidian](#plans-in-obsidian)
- [Inspo](#inspo)
- [Commands](#commands)
- [The online demo](#the-online-demo)
- [Credits](#credits)

![Home](docs/home.png)

| Workouts | Planner |
|---|---|
| ![Workout stats](docs/workouts.png) | ![Planner: tasks beside the week](docs/planner.png) |

## What's in it

- **Home**: today's date, a quote of the day, today's Chinese words, your workout streaks and today's plan, what's left of today's budget, and your open uni tasks from Todoist ([Todoist](#todoist)).
- **Language**: Chinese (HSK) words in three lists (to learn, to revise, learnt). Learnt words come back to revise after a week by themselves.
- **Workouts**: log sets (several at once, or a whole plan in one go), make plans with their own icons and put them on days of the week; This week shows what you did on the days gone by and what's planned for the rest. Stats has a month calendar with your plan icons, a shoe on run days and your week streak, which days you train most, a heatmap of your workout types over 12 weeks, and your running from Strava. History lists every workout and every run. Your plans can also be copied into an Obsidian note ([Plans in Obsidian](#plans-in-obsidian)). Any list (a plan's exercises, a day's log) reorders by dragging the dash handle on the right of each row.
- **Finance**: expenses against a daily and a monthly budget (with a pie of where it went), savings balances by month, and your investments (read from Interactive Brokers and Wise if you connect them). Expenses can also be jotted in your Obsidian daily notes and logged with one command ([Expenses from Obsidian](#expenses-from-obsidian)).
- **eLearn**: with `elearn` installed, Courses and Faculty tabs that read Sunway University's eLearn and Outlook ([eLearn and Outlook](#elearn-and-outlook)); Settings holds your courses, the eLearn sign-in and the Todoist token.
- **Quotes** and **Thoughts**: little notebooks with tags.
- **Inspo**: a pinboard for pictures, videos, notes and links, split into boards ([Inspo](#inspo)).
- **Planner**: your Todoist tasks beside a week of your calendars, as a tab ([Planner](#planner)).

Keys: Tab and Shift+Tab move between fields and buttons, as on any web page; Esc leaves the field you're typing in and / goes to the page's first one; [ and ] step through the top menu and ? (or the question mark in the top bar) lists the keys; f puts small letters on everything you can click or type in, and typing them uses it (as in Vimium); Shift+1, 2, 3... open a page's tabs in order (the number sits faint in each tab's corner), like Investments or Expenses on Finance (pages are picked from the top menu; right-click Workouts or Finance there to jump straight to its stats, or Expenses for Finance). In the workout log form, Enter steps from the exercise to reps, weight and the next set, and Ctrl+Enter logs it (in the Finance expense form, Ctrl+Enter adds the expense). A drag handle with focus moves its row with the up and down arrow keys.

## Install

### 1. Requirements

Linux, Python 3.11+, SQLite and `xdg-utils` (it opens your browser). A CJK font (`noto-fonts-cjk`) is needed for Chinese characters. On Arch:

```bash
sudo pacman -S --needed python sqlite xdg-utils noto-fonts-cjk
```

### 2. Datasette

skyydb needs Datasette **1.0a41**, and the `datasette` command must end up on your PATH. Any one of these works:

```bash
# uv (sudo pacman -S uv)
uv tool install --prerelease=allow 'datasette==1.0a41'

# pipx
pipx install --pip-args=--pre 'datasette==1.0a41'

# plain pip, in a virtual environment
python -m venv ~/.venvs/datasette
~/.venvs/datasette/bin/pip install --pre 'datasette==1.0a41'
ln -s ~/.venvs/datasette/bin/datasette ~/.local/bin/datasette
```

### 3. skyydb

Clone it wherever you want your data to live: the databases and `backups/` are created inside this folder and stay out of git.

```bash
git clone https://github.com/l4n1skyy/skyydb.git
cd skyydb
ln -s "$PWD/bin/skyydb" ~/.local/bin/skyydb   # any folder on your PATH works
```

## Choose your features

The features are `chinese` (the Language page), `workouts`, `finance`, `work`, `elearn` (the eLearn page's Courses and Faculty tabs, for Sunway University students), `quotes`, `thoughts`, `inspo` and `planner` (no database of its own). Install just the ones you want:

```bash
skyydb install finance workouts chinese
```

Only those get a database, a page and a spot on the dashboard. Leave the names out to install everything. If you never run it, you get all of them except `planner`. Run it again any time to change the choice: the data of a feature you drop stays in its file, just hidden. `skyydb features` shows what's installed.

## Run it

```bash
skyydb             # starts the app and opens http://127.0.0.1:8001 in your browser
skyydb autostart   # optional: start it whenever you log in (skyydb autostart off undoes it)
```

Each page has a plain address: `/language`, `/workouts`, `/finance`, `/quotes`, `/thoughts`, `/inspo`, `/work`, `/planner` and `/settings` (any case works, `/Language` too). The raw data of each database is at `/<database>-db`, e.g. `/finance-db/expenses`.

## Settings

**Settings** (the cog, top right) is behind a password: the first time, it asks you to set one. It's where you:

- **rename pages** (the menu, their headings and Home use the new names), give them an **icon** (a searchable picker of pixel icons) and **hide** them from the menu;
- **order the menu**: drag a page by the dash handle on its row (or drag the names in the top menu itself);
- **lock pages** with a password: a locked page shows blurred in the menu, its raw data is locked too, and on Home its widget is a blank card with a lock. Opening any of them (or the open lock in the top right) asks for the password in a popup, and typing it once unlocks every locked page. They stay open for a few minutes after you last used the app (you choose how many); the closed lock there locks them again, and so does restarting the app;
- **choose Home's widgets**, switching each on or off, and the **clock font** (the big date): RuneScape Quill or Cozette;
- **browse the raw data**: every database, opening Datasette's own pages (at `/<database>-db`) where you can see and edit every row.

Settings are kept in `settings.json` in this folder (out of git; the password is stored only as a scrypt hash).

## Strava

Workouts can read every activity you've logged on Strava: your running shows on its Stats tab (totals on top, a shoe on run days in the calendar, distance per week), every run is listed on History, and a run counts towards your streaks. Make a plan called "Run" and every Strava run counts as that plan done, with nothing to log. A small scraper in [`scrapers/strava`](scrapers/strava) signs in to strava.com as you and reads your "My Activities" list (every activity, private ones too). Scraping is against Strava's terms, so it reads only your own account, slowly.

It needs [uv](https://docs.astral.sh/uv/) and Chromium (`sudo pacman -S uv chromium`). Set it up once:

```bash
cd scrapers/strava
UV_PROJECT_ENVIRONMENT=~/.local/share/venvs/strava uv sync
```

Then paste your profile link on **Workouts → Settings** and press **Sign in to Strava**: a browser window opens, you sign in (Google works too), and it reads everything. After that, opening Stats (or **Sync now**, or `skyydb strava`) adds what's new. No password is stored; your Strava cookies stay in `~/.local/share/strava/`. More in [its README](scrapers/strava/README.md).

## eLearn and Outlook

For Sunway University students: with the `elearn` feature, the eLearn page gets a **Courses** tab and a **Faculty** tab that read your eLearn (activity stream, every course's announcements, course messages and your grades) and your Outlook inbox from this semester, newest first.

- **Courses** shows your subjects, with a chip per course: sub-tabs **New** (the last 7 days), **Assessments**, **Classes** and **Other**.
- **Faculty** shows the faculty, school and career pages and other mail: **New**, **Internships**, **Events**, **Opportunities**, **Notices** and **Other**.
- Each row shows the next date the post talks about (an event, a deadline, "Week 9"), and every list is split into **Upcoming** and **Past** (every date in it has gone by). Opening a row shows the whole post or email, with links to eLearn and Outlook.
- Reminders, reposts and the email copy of an announcement show once. Left out: files put up with nothing said about them, "New course available", student evaluation surveys and eLearn's automatic mails (due soon, submission received, ...).

The scraper is in [`scrapers/elearn`](scrapers/elearn); set it up once:

```bash
cd scrapers/elearn
UV_PROJECT_ENVIRONMENT=~/.local/share/venvs/elearn uv sync
```

Then on **eLearn → Settings**, under **eLearn and Outlook**, save your Sunway ID and password. They go to `~/.config/elearn/credentials`, readable by you alone, never into this folder, and the password isn't shown again. **Sign in to Outlook** opens a window once so you can approve the sign-in on your phone (Microsoft asks again about every two weeks); **Sign in to eLearn** does the same if eLearn ever wants a code. After that, **Refresh** on the Courses or Faculty tab reads everything again (about a minute). More in [its README](scrapers/elearn/README.md).

## Todoist

Home's **Uni tasks** card lists the open tasks of your Todoist project called `uni` (and its sub-projects), soonest first. Make a personal API token in Todoist (**Settings → Integrations → Developer**) and paste it on **eLearn → Settings**, under **Todoist**. It's tried first, then kept in `~/.config/skyydb/todoist`, readable by you alone, never in this folder. (`$TODOIST_API_TOKEN` works too.) Home asks Todoist when it opens, at most every two minutes, and shows the last list if Todoist can't be reached. Tasks open in Todoist; nothing is changed there.

## Planner

A tab laid out like the two windows below: Todoist's Today on the left (what's due today or overdue, a list per project, the rest folded away) and a week of your calendars on the right. Tick a task to finish it, or add one under its project the way you would in Todoist (`essay friday 5pm p1`; with no date it's due today). Calendars are read-only, and Google's calendar feed doesn't say which events you coloured, so each calendar gets one colour.

It isn't on until you ask for it: name it in `skyydb install`, with the others you want (`skyydb install finance workouts planner`).

Set it up on **Planner → Settings**:

- **Todoist**: your API token (the same one as [Todoist](#todoist) above).
- **Calendars**: in Google Calendar, **Settings →** a calendar **→ Integrate calendar →** copy **Secret address in iCal format**. Add one per calendar; any iCal address works. Google can take a while to put a change in that feed.

Both stay in `~/.config/skyydb/`, readable by you alone. It's skyydb's own view, because Google Calendar and Todoist don't let themselves be put inside another page. For the real apps with the same look, see below.

## Calendar and Todoist windows

[`skyyskin/`](skyyskin) is a separate, optional Chromium extension: it trims the real Google Calendar and Todoist down and styles them like skyydb. It works without the rest of skyydb.

![Todoist and Google Calendar side by side with skyyskin](docs/skyyskin.png)

- **Calendar**: week view only, no side panel, search or account buttons (`/` still searches, `s` opens settings). Events you coloured yourself are filled with that colour.
- **Todoist**: the sidebar keeps Inbox, Today and My Projects.
- **Sync shared** (optional): copies events from your calendars into one you can share, as bare labels (`UNI`, `WORK`, `EVENT`, `PERSONAL`) with no descriptions, places or guests.

To install it:

1. Get the font: `cp static/fonts/cozette/CozetteVector.ttf ~/.local/share/fonts/ && fc-cache`
2. In Chromium, open `chrome://extensions`, turn on **Developer mode**, press **Load unpacked** and pick the `skyyskin` folder.
3. Set Calendar and Todoist to their dark themes, in English.
4. `./skyyskin/open.sh` opens both as app windows.

I keep them on one workspace, Todoist 30% and Calendar 70%. On Hyprland (Lua config), these send them there:

```lua
hl.window_rule({ match = { class = "^chrome-app.todoist.com__app-Default$" }, workspace = "9" })
hl.window_rule({ match = { class = "^chrome-calendar.google.com__-Default$" }, workspace = "9" })
```

Colours are in `skyyskin/palette.css`. For **Sync shared**, press **Shared settings** on Calendar and follow the steps there: it needs your own Google OAuth client, and a calendar to copy into (one called `shared` is picked by itself). The sign-in is kept in your browser only.

Google and Todoist change their pages now and then, so a piece of the styling may need fixing when they do.

## Expenses from Obsidian

Jot expenses into your Obsidian daily notes as you go, one per line, tagged `#expenses`:

```
2.5 - Food - nasi lemak #expenses
3.5 - Household #expenses
```

That's amount, category, then a note if you like. The [Obsidian plugin](obsidian/) logs them: run **Log #expenses from daily notes** from the command palette, or click the wallet in the left ribbon. It goes through every note in your daily notes folder (`journals/daily` unless you change it in the plugin's settings), saves each line as an expense dated by its note's name (`21-11-2026` or `2026-11-21`), and takes the saved lines out of the notes. A line it can't save, like one with a category Finance doesn't have, stays in the note with `⚠ failed: why` after it; fix it and run again. It only works on the computer skyydb runs on, so lines you write on your phone get logged when you next run it there.

To install it, copy the plugin into your vault and turn it on under **Settings → Community plugins**:

```bash
mkdir -p "<your vault>/.obsidian/plugins/skyydb"
cp obsidian/main.js obsidian/manifest.json "<your vault>/.obsidian/plugins/skyydb/"
```

## Plans in Obsidian

On **Workouts → Settings**, under **Plans in Obsidian**, give the path of a note in your vault (`~/Notes/Workouts.md`, say; it's made if it isn't there yet). Every plan is written into it: a `# heading` per plan, its notes, then a table of its exercises with the columns that plan fills in (sets, reps, weight, notes). The note is rewritten whenever you add, save, reorder or delete a plan (on the Plans tab or on the raw data pages) and when the app starts. Only the part between its two `%%` marker lines is the app's, so the note's properties and anything you write above or below them stay. Change plans in skyydb: edits inside that part get overwritten.

## Inspo

Drop pictures or videos anywhere on the page, paste with Ctrl+V (a screenshot, some words, a link), or press **+ Add** to write a note or add a link. A link straight to a picture or video file downloads it; any other link (a YouTube page, say) is kept as a link. A video plays silently while the pointer is on it, and with sound and controls when you click it. Boards sit at the top as #hashtags, each a page of its own, and whatever you drop or paste while a board is open goes on it. The page opens on the first board (drag the hashtags to reorder them). Drag a pin onto another #board to move it there. Everything is on at least one board, so deleting a board also deletes what's only on it. Click a pin to see it big or delete it (← and → move between pins); a note's words, link and boards can be changed there too. Boards are made, renamed and deleted under the page's **Settings**.

Pictures (PNG, JPEG, GIF, WebP or AVIF, up to 40 MB each) and videos (MP4, MOV or WebM, up to 500 MB each) are saved in the `inspo/` folder here, out of git, and copied to `backups/inspo/` with the daily backup; a deleted one is moved there too. Videos are kept as they are, so one in a format your browser can't play (often HEVC from a phone) says so on its pin.

## Commands

| Command | What it does |
|---|---|
| `skyydb` | Starts the app if needed, backs up the databases and opens the browser |
| `skyydb install [features]` | Chooses which features are installed (no names = all) |
| `skyydb features` | Lists which features are installed |
| `skyydb status` | Shows whether it's running and a summary of your data |
| `skyydb import FILE` | Imports Chinese words from a CSV, or finance data from Google Sheets exports |
| `skyydb sync` | Moves learnt words you haven't studied for a while back to "to revise" (also done by itself while the app runs) |
| `skyydb backup` | Copies the databases into `backups/` (also done once a day, keeping 14) |
| `skyydb strava [all\|login]` | Reads your new Strava activities (`all`: every one again; `login`: sign in first) |
| `skyydb restart` / `skyydb stop` | Restarts or stops the app (restart after editing `plugins/app.py`) |
| `skyydb autostart` | Starts the app at login (`skyydb autostart off` undoes it) |

## The online demo

[skyydb.vercel.app](https://skyydb.vercel.app) is the same app over made-up data: [`demo/seed.py`](demo/seed.py) builds the databases when it starts, and [`api/index.py`](api/index.py) serves them on Vercel with every change refused and nothing fetched. It wears my desktop themes and a few others (`demo/themes`). `vercel.json`, `requirements.txt` and `.vercelignore` are only for that.

## Credits

Bundled in `static/fonts/`, each with its licence:

- [Pixicons](https://www.pixicons.io) (MIT): the pixel icons for pages and plans (a few more sports icons were drawn for skyydb, in `static/fonts/pixicons/extra.json`)
- [HackerNoon Pixel Icon Library](https://github.com/hackernoon/pixel-icon-library) (MIT): more pixel icons
- [Cozette](https://github.com/slavfox/Cozette) (MIT): the app's small glyphs (tick, calendar, handle)
- [RuneScape Quill 8](https://github.com/RuneStar/fonts) from RuneStar's Old School RuneScape fonts (CC0): the font of quotes and thoughts

Quotes come from [ZenQuotes](https://zenquotes.io), share prices from Yahoo Finance.

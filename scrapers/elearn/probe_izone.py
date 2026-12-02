"""Look at iZone's login page and write down what its form looks like (no password, no page text).

iZone only opens on the university wifi, so run this once while you're on it:

    ~/.local/share/venvs/elearn/bin/python scrapers/elearn/probe_izone.py

It writes ~/.local/share/elearn/izone-probe.json (where it was sent, the form's fields and buttons) and
izone-probe.png (a screenshot of the login page). Nothing is typed in or submitted.
"""
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

OUT = Path.home() / ".local/share/elearn"
CHROMIUM = "/usr/bin/chromium"
START = "https://izone.sunway.edu.my/"


def short(url):  # host and path only: a query string can carry tokens
    u = urlsplit(url)
    return f"{u.scheme}://{u.netloc}{u.path}"


def describe(frame):
    return frame.evaluate("""() => {
      const vis = (e) => e.getClientRects().length > 0;
      const pick = (e, keys) => Object.fromEntries(keys.map((k) => [k, (e.getAttribute(k) || '').slice(0, 80)]).filter(([, v]) => v));
      return {
        inputs: [...document.querySelectorAll('input, select, textarea')].map((e) => ({ tag: e.tagName.toLowerCase(), visible: vis(e), ...pick(e, ['type', 'id', 'name', 'placeholder', 'autocomplete']) })),
        buttons: [...document.querySelectorAll('button, a, input[type=button], input[type=submit], [role=button]')].filter(vis)
          .map((e) => ({ tag: e.tagName.toLowerCase(), text: (e.textContent || e.value || '').trim().replace(/\\s+/g, ' ').slice(0, 40), ...pick(e, ['id', 'class', 'type']) })).slice(0, 40),
        forms: [...document.forms].map((f) => ({ ...pick(f, ['id', 'method']), action: (f.action || '').split('?')[0] })),
      };
    }""")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    chain = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROMIUM, headless=True)
        page = browser.new_context(viewport={"width": 1280, "height": 900}).new_page()
        page.on("framenavigated", lambda f: chain.append(short(f.url)) if f == page.main_frame else None)
        try:
            page.goto(START, wait_until="domcontentloaded", timeout=30000)
        except Exception as e:
            sys.exit(f"Couldn't open iZone ({type(e).__name__}): are you on the university wifi?")
        page.wait_for_timeout(6000)  # let its redirects and scripts settle
        info = dict(redirects=chain, final=short(page.url), title=page.title()[:80], frames=[])
        for frame in page.frames:
            try:
                info["frames"].append(dict(url=short(frame.url), **describe(frame)))
            except Exception:
                pass
        page.screenshot(path=str(OUT / "izone-probe.png"))
        browser.close()
    (OUT / "izone-probe.json").write_text(json.dumps(info, indent=2))
    print(f"Wrote {OUT / 'izone-probe.json'} and izone-probe.png: it ended on {info['final']}")


if __name__ == "__main__":
    main()

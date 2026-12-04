"""Write the browser userscript that signs you in to Sunway eLearn (and iZone) by itself.

    make_userscript.py           write ~/.local/share/elearn/sunway-autologin.user.js
    make_userscript.py --dry     the same, but the script only fills the form and never presses Sign in (for testing)

The script is for Violentmonkey (or Tampermonkey) in Zen/Firefox. It holds your Sunway ID and password, taken from
~/.config/elearn/credentials, so it is written next to the scraper's browser profile (mode 600) and never into the repo.
Run this again after you change the password in skyydb.
"""
import json
import os
import sys
from pathlib import Path

CREDS = Path.home() / ".config/elearn/credentials"
OUT = Path.home() / ".local/share/elearn/sunway-autologin.user.js"

TEMPLATE = r"""// ==UserScript==
// @name         Sunway auto login
// @description  Signs you in to Sunway eLearn (and iZone) through the Sunway ID page. Made by skyydb's scrapers/elearn/make_userscript.py
// @match        https://elearn.sunway.edu.my/*
// @match        https://pinwheel.sunway.edu.my/*
// @run-at       document-idle
// @grant        none
// ==/UserScript==
(() => {
  const USER = __USER__, PASS = __PASS__, DRY = __DRY__;
  const KEY = "sunwayAutoLoginTimes";
  const visible = (el) => !!el && el.getClientRects().length > 0;
  const fill = (el, value) => {  // set it the way a keyboard would, so the page's own scripts notice
    el.focus();
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(el, value);
    el.dispatchEvent(new Event("input", { bubbles: true }));
    el.dispatchEvent(new Event("change", { bubbles: true }));
  };
  let ticks = 0;
  const timer = setInterval(() => { if (++ticks > 60 || step()) clearInterval(timer); }, 500);

  // true when there is nothing more to do on this page
  function step() {
    if (location.host.startsWith("pinwheel.")) {            // the Sunway ID form (ADFS)
      const user = document.querySelector("#userNameInput"), pass = document.querySelector("#passwordInput"), go = document.querySelector("#submitButton");
      if (!user || !pass || !go) return false;
      const error = document.querySelector("#errorText");
      if (error && error.textContent.trim()) return true;    // it said no: don't try the same thing again
      // two goes at most in two minutes: a loop stops, a later sign-in in the same tab still works
      const recent = JSON.parse(sessionStorage.getItem(KEY) || "[]").filter((t) => Date.now() - t < 120000);
      if (recent.length >= 2) return true;
      sessionStorage.setItem(KEY, JSON.stringify([...recent, Date.now()]));
      fill(user, USER);
      fill(pass, PASS);
      if (!DRY) go.click();
      return true;
    }
    // eLearn's own login page: accept the privacy dialog, then choose Sunway ID
    const agree = document.querySelector("#agree_button");
    if (visible(agree)) { agree.click(); return false; }
    const choose = [...document.querySelectorAll("button, a, input[type=button]")]
      .find((el) => visible(el) && (el.textContent || el.value || "").trim() === "Sunway ID");
    if (choose) { if (!DRY) choose.click(); return true; }
    return false;
  }
})();
"""


def main():
    try:
        creds = dict(line.split("=", 1) for line in CREDS.read_text().splitlines() if "=" in line)
        user, password = creds["ELEARN_USER"], creds["ELEARN_PASS"]
    except (OSError, KeyError):
        sys.exit("No saved Sunway ID and password: save them in skyydb (eLearn > Settings) first.")
    script = (TEMPLATE.replace("__USER__", json.dumps(user)).replace("__PASS__", json.dumps(password))
              .replace("__DRY__", "true" if "--dry" in sys.argv else "false"))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(OUT, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(script)
    os.chmod(OUT, 0o600)
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()

#!/bin/sh
# Opens Todoist and Google Calendar as app windows. One after the other: started at
# the same moment from a closed browser, one of the two windows can get lost.
#   BROWSER_APP=brave ./open.sh   to use another Chromium-based browser
browser=${BROWSER_APP:-chromium}
"$browser" --app=https://app.todoist.com/app >/dev/null 2>&1 &
sleep 3
"$browser" --app=https://calendar.google.com >/dev/null 2>&1 &

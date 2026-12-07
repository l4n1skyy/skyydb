// Copies titles from your other calendars into one calendar you can share.
//
// Pure logic, no browser calls: `api` is handed in (shared.js gives it real Google
// Calendar calls, the test gives it a fake), so this file runs in Node too.
//
// What gets copied is the time and a title. Never the description, place,
// guests, links or reminders. The title is the calendar's label (UNI, WORK,
// EVENT, PERSONAL), or "LABEL: original title" if you turn that on.
// Every copy carries a private tag with where it came from, so a sync can tell
// its own copies from events made by hand in that calendar, and leaves those alone.

export const LABELS = ['UNI', 'WORK', 'EVENT', 'PERSONAL'];

export const DEFAULTS = {
  daysBack: 7,
  daysForward: 60,
  titleMode: 'label', // 'label' | 'label+title'
};

const TAG = 'skyyshared';

// `fullAllDay` is a per-calendar switch: an all-day event keeps its full title
// instead of the label.

// Calendars whose all-day events keep their full title until you choose otherwise.
const FULL_BY_NAME = new Set(['uni', 'work', 'default']);

// A calendar that isn't set up yet is matched by its name.
const BY_NAME = { uni: 'UNI', timetable: 'UNI', work: 'WORK', default: 'EVENT' };

export const calName = (cal) => (cal.summaryOverride || cal.summary || '').trim();

export function defaultTarget(calendars) {
  return calendars.find((c) => calName(c).toLowerCase() === 'shared')?.id ?? null;
}

// Which label a calendar gets and whether it is copied, from what's saved and,
// where nothing is saved, from its name.
export function sourceFor(cal, saved = {}) {
  const set = saved[cal.id];
  if (set) return { on: !!set.on, label: LABELS.includes(set.label) ? set.label : 'EVENT', fullAllDay: set.fullAllDay ?? FULL_BY_NAME.has(calName(cal).toLowerCase()) };
  const label = BY_NAME[calName(cal).toLowerCase()];
  return { on: !!label, label: label ?? 'EVENT', fullAllDay: FULL_BY_NAME.has(calName(cal).toLowerCase()) };
}

export function titleFor(label, original, mode) {
  const text = (original || '').trim();
  return mode === 'label+title' && text ? `${label}: ${text}` : label;
}

// "Same moment" for a start or end, however Google spells the zone.
function when(t) {
  if (!t) return '';
  if (t.date) return `d${t.date}`;
  return `t${Date.parse(t.dateTime)}`;
}

function wanted(ev, label, sourceId, mode, fullAllDay) {
  // an all-day event has start.date instead of start.dateTime
  const full = fullAllDay && ev.start?.date && (ev.summary || '').trim();
  return {
    key: `${sourceId}|${ev.id}`,
    summary: full || titleFor(label, ev.summary, mode),
    start: ev.start.date ? { date: ev.start.date } : { dateTime: ev.start.dateTime },
    end: ev.end.date ? { date: ev.end.date } : { dateTime: ev.end.dateTime },
    colorId: ev.colorId || null,
    stamp: `${when(ev.start)}|${when(ev.end)}`,
  };
}

const declined = (ev) => ev.attendees?.some((a) => a.self && a.responseStatus === 'declined');

async function inPool(items, size, work) {
  const queue = [...items];
  const results = [];
  const runners = Array.from({ length: Math.min(size, queue.length) }, async () => {
    while (queue.length) results.push(await work(queue.shift()));
  });
  await Promise.all(runners);
  return results;
}

/**
 * api.calendars()                      -> [{ id, summary, summaryOverride, accessRole, primary }]
 * api.events(calId, { timeMin, timeMax, singleEvents }) -> [event]   (all pages)
 * api.insert(calId, body) / api.patch(calId, id, body) / api.remove(calId, id)
 *
 * settings: { target, sources: { [calId]: { on, label } }, daysBack, daysForward, titleMode }
 */
export async function sync(api, settings, now = new Date()) {
  const cfg = { ...DEFAULTS, ...settings };
  const calendars = await api.calendars();

  const targetId = cfg.target || defaultTarget(calendars);
  const target = calendars.find((c) => c.id === targetId);
  if (!target) throw new Error('No target calendar. Pick the calendar to copy into in the shared settings.');
  if (!['owner', 'writer'].includes(target.accessRole)) throw new Error(`Can't write to "${calName(target)}".`);

  const sources = calendars
    .filter((c) => c.id !== targetId)
    .map((c) => ({ cal: c, ...sourceFor(c, cfg.sources) }))
    .filter((s) => s.on);
  if (!sources.length) throw new Error('No calendars are switched on to copy from.');

  const day = new Date(now);
  day.setHours(0, 0, 0, 0);
  const timeMin = new Date(day.getTime() - cfg.daysBack * 864e5).toISOString();
  const timeMax = new Date(day.getTime() + (cfg.daysForward + 1) * 864e5).toISOString();

  // what should be in the shared calendar
  const want = new Map();
  const perSource = {};
  let painted = 0; // events with a palette colour of their own
  let labelled = 0; // events with a custom colour label (eventLabelId)
  for (const { cal, label, fullAllDay } of sources) {
    const events = await api.events(cal.id, { timeMin, timeMax, singleEvents: true });
    let n = 0;
    for (const ev of events) {
      if (ev.status === 'cancelled' || !ev.start || !ev.end || declined(ev)) continue;
      const w = wanted(ev, label, cal.id, cfg.titleMode, fullAllDay);
      want.set(w.key, w);
      if (w.colorId) painted++;
      if (ev.eventLabelId) labelled++;
      n++;
    }
    perSource[calName(cal)] = n;
  }

  // what it has from earlier syncs
  const have = new Map();
  const extra = [];
  const mine = (await api.events(targetId, { timeMin, timeMax, singleEvents: true }))
    .filter((e) => e.status !== 'cancelled' && e.extendedProperties?.private?.[TAG]);
  for (const ev of mine) {
    const key = ev.extendedProperties.private[TAG];
    if (have.has(key)) extra.push(ev); // a duplicate
    else have.set(key, ev);
  }

  const todo = [];
  const sum = { added: 0, updated: 0, removed: 0, same: 0, painted, labelled, perSource };
  for (const [key, w] of want) {
    const ev = have.get(key);
    // a patch that turns an all-day event into a timed one must clear the other field
    const clear = (t) => ({ date: null, dateTime: null, ...t });
    // an event's own colour comes along (a missing one clears the copy's)
    const body = { summary: w.summary, start: clear(w.start), end: clear(w.end), colorId: w.colorId };
    if (!ev) {
      todo.push(() => api.insert(targetId, {
        summary: w.summary,
        start: w.start,
        end: w.end,
        ...(w.colorId && { colorId: w.colorId }),
        reminders: { useDefault: false }, // a copy shouldn't ring a second time
        extendedProperties: { private: { [TAG]: key } },
      }));
      sum.added++;
    } else if (ev.summary !== w.summary || (ev.colorId || null) !== w.colorId
      || `${when(ev.start)}|${when(ev.end)}` !== w.stamp) {
      todo.push(() => api.patch(targetId, ev.id, body));
      sum.updated++;
    } else sum.same++;
  }
  for (const [key, ev] of have) {
    if (!want.has(key)) { todo.push(() => api.remove(targetId, ev.id)); sum.removed++; }
  }
  for (const ev of extra) { todo.push(() => api.remove(targetId, ev.id)); sum.removed++; }

  await inPool(todo, 4, (job) => job());
  return sum;
}

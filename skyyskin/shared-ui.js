// The shared-calendar buttons on Google Calendar: "Sync shared" and "Shared settings".
// The work is done by shared.js in the background; this only draws and asks.
// Styles are in shared.css (skin.js loads it, so edits show live).
(() => {
  const ask = (message) => new Promise((done) => {
    try {
      chrome.runtime.sendMessage(message, (reply) => {
        if (chrome.runtime.lastError || !reply) done({ ok: false, error: 'The extension was reloaded. Restart Chromium.' });
        else done(reply);
      });
    } catch {
      done({ ok: false, error: 'The extension was reloaded. Restart Chromium.' });
    }
  });

  const h = (tag, props = {}, ...kids) => {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(props)) {
      if (k === 'class') el.className = v;
      else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
      else if (v === true) el.setAttribute(k, '');
      else if (v !== false && v != null) el.setAttribute(k, v);
    }
    el.append(...kids.flat().filter((x) => x != null && x !== false));
    return el;
  };

  const clock = (t) => new Date(t).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  const result = (s) => `+${s.added} ~${s.updated} -${s.removed}`;

  // ---- the two buttons ----
  const note = h('span', { class: 'sk-shared-note' });
  const syncButton = h('button', { class: 'sk-shared-btn sk-shared-primary', type: 'button', onclick: () => doSync() }, 'Sync shared');
  const setButton = h('button', { class: 'sk-shared-btn', type: 'button', onclick: () => openSettings() }, 'Shared settings');
  const bar = h('div', { id: 'sk-shared-bar' }, note, syncButton, setButton);

  let noteTimer;
  const say = (text, kind = '', ms = 8000) => {
    note.textContent = text;
    note.className = `sk-shared-note ${kind}`;
    clearTimeout(noteTimer);
    if (ms) noteTimer = setTimeout(() => { note.textContent = ''; }, ms);
  };

  async function doSync() {
    if (syncButton.disabled) return;
    syncButton.disabled = true;
    syncButton.textContent = 'Syncing...';
    say('', '', 0);
    const reply = await ask({ type: 'shared:sync' });
    syncButton.disabled = false;
    syncButton.textContent = 'Sync shared';
    if (reply.ok) {
      say(`Synced ${clock(Date.now())}  ${result(reply.data)}`, 'ok');
    } else if (reply.code === 'not_connected') {
      say(reply.error, 'bad', 0);
      openSettings();
    } else {
      say(reply.error, 'bad', 15000);
    }
    if (panel) refreshStatus();
  }

  // ---- settings ----
  let panel = null;
  let model = null; // what the panel is showing

  const field = (label, input, hint) => h('label', { class: 'sk-shared-field' },
    h('span', { class: 'sk-shared-label' }, label), input, hint && h('span', { class: 'sk-shared-hint' }, hint));

  const section = (title, ...kids) => h('section', { class: 'sk-shared-section' }, h('h3', {}, title), ...kids);

  function close() {
    panel?.remove();
    panel = null;
  }

  function statusText(s) {
    if (!s) return 'Not synced yet.';
    if (s.error) return `Last try ${clock(s.at)} failed: ${s.error}`;
    return `Last sync ${clock(s.at)} (${new Date(s.at).toLocaleDateString([], { day: 'numeric', month: 'short' })}): ${result(s.summary)}, ${s.summary.same} already there, ${s.summary.painted ?? '?'} with a palette colour, ${s.summary.labelled ?? '?'} with a custom one.`;
  }

  async function refreshStatus() {
    const reply = await ask({ type: 'shared:state' });
    const el = panel?.querySelector('.sk-shared-last');
    if (reply.ok && el) el.textContent = statusText(reply.data.status);
  }

  async function openSettings() {
    if (panel) return;
    const backdrop = h('div', { id: 'sk-shared-panel', onmousedown: (e) => { if (e.target === backdrop) close(); } });
    panel = backdrop;
    document.documentElement.append(backdrop);
    backdrop.append(h('div', { class: 'sk-shared-box' }, h('p', { class: 'sk-shared-hint' }, 'Loading...')));
    const reply = await ask({ type: 'shared:state' });
    if (!panel) return;
    if (!reply.ok) { backdrop.firstChild.replaceChildren(h('p', { class: 'sk-shared-error' }, reply.error)); return; }
    model = reply.data;
    render();
    if (model.connected) loadCalendars();
  }

  let calendars = null; // { target, calendars } from Google
  let calendarError = '';

  async function loadCalendars() {
    calendars = null;
    calendarError = '';
    const holder = panel?.querySelector('.sk-shared-calendars');
    holder?.replaceChildren(h('p', { class: 'sk-shared-hint' }, 'Loading your calendars...'));
    const reply = await ask({ type: 'shared:calendars' });
    if (!panel) return;
    if (reply.ok) calendars = reply.data;
    else calendarError = reply.error;
    if (reply.code === 'not_connected') model.connected = false;
    render();
  }

  // the form as it stands, to save or sync
  function collect() {
    const q = (sel) => panel.querySelector(sel);
    const patch = {
      clientId: q('[name=clientId]').value.trim(),
      clientSecret: q('[name=clientSecret]').value.trim(),
      daysBack: Math.max(0, Math.min(365, Number(q('[name=daysBack]').value) || 0)),
      daysForward: Math.max(1, Math.min(365, Number(q('[name=daysForward]').value) || 60)),
      titleMode: q('[name=titleMode]').value,
    };
    if (calendars) {
      patch.target = q('[name=target]').value || null;
      patch.sources = {};
      for (const row of panel.querySelectorAll('.sk-shared-source')) {
        patch.sources[row.dataset.id] = {
          on: row.querySelector('.sk-shared-check input').checked,
          fullAllDay: row.querySelector('.sk-shared-allday input').checked,
          label: row.querySelector('select').value,
        };
      }
    }
    return patch;
  }

  const msg = (text, kind = '') => {
    const el = panel?.querySelector('.sk-shared-msg');
    if (el) { el.textContent = text; el.className = `sk-shared-msg ${kind}`; }
  };

  async function save(then) {
    const reply = await ask({ type: 'shared:save', patch: collect() });
    if (!reply.ok) { msg(reply.error, 'bad'); return false; }
    msg('Saved.', 'ok');
    then?.();
    return true;
  }

  async function connect() {
    msg('Waiting for Google...');
    const reply = await ask({ type: 'shared:connect', patch: collect() });
    if (!panel) return;
    if (!reply.ok) { msg(reply.error, 'bad'); return; }
    const fresh = await ask({ type: 'shared:state' });
    if (fresh.ok) model = fresh.data;
    msg('Connected.', 'ok');
    render();
    loadCalendars();
  }

  async function disconnect() {
    await ask({ type: 'shared:disconnect' });
    model.connected = false;
    calendars = null;
    render();
  }

  function googleSection() {
    const s = model.settings;
    const steps = h('details', { class: 'sk-shared-steps' },
      h('summary', {}, 'How to get the id and secret (once)'),
      h('ol', {},
        h('li', {}, 'console.cloud.google.com: make a project, then APIs & Services > Library > Google Calendar API > Enable.'),
        h('li', {}, 'OAuth consent screen: user type External, add yourself as a test user, then Publish app so it is "In production". Left in Testing, Google signs you out every 7 days.'),
        h('li', {}, 'Credentials > Create credentials > OAuth client ID > type Web application. Put the redirect address below in "Authorised redirect URIs".'),
        h('li', {}, 'Copy the client id and secret here and press Connect. Google warns the app is unverified: Advanced > continue.')),
    );
    return section('Google',
      h('p', { class: model.connected ? 'sk-shared-ok' : 'sk-shared-hint' }, model.connected ? 'Connected.' : 'Not connected.'),
      field('Client id', h('input', { name: 'clientId', type: 'text', value: s.clientId || '', spellcheck: 'false', autocomplete: 'off' })),
      field('Client secret', h('input', { name: 'clientSecret', type: 'password', value: '', placeholder: s.hasSecret ? 'saved (type to replace)' : '', autocomplete: 'off' })),
      field('Redirect address', h('input', { type: 'text', value: model.redirect, readonly: true, onfocus: (e) => e.target.select() })),
      h('div', { class: 'sk-shared-row' },
        h('button', { class: 'sk-shared-btn sk-shared-primary', type: 'button', onclick: connect }, model.connected ? 'Connect again' : 'Connect'),
        model.connected && h('button', { class: 'sk-shared-btn', type: 'button', onclick: disconnect }, 'Disconnect')),
      steps);
  }

  function calendarsSection() {
    if (!model.connected) return section('Calendars', h('p', { class: 'sk-shared-hint' }, 'Connect to Google first.'));
    const holder = h('div', { class: 'sk-shared-calendars' });
    if (calendarError) holder.append(h('p', { class: 'sk-shared-error' }, calendarError));
    else if (!calendars) holder.append(h('p', { class: 'sk-shared-hint' }, 'Loading your calendars...'));
    else {
      const target = h('select', { name: 'target', onchange: (e) => { current = e.target.value; rows(); } },
        h('option', { value: '' }, '(pick one)'),
        ...calendars.calendars.filter((c) => c.writable).map((c) => h('option', { value: c.id, selected: c.id === calendars.target }, c.name)));
      let current = calendars.target;
      const list = h('div', { class: 'sk-shared-sources' });
      const rows = () => {
        list.replaceChildren(...calendars.calendars.filter((c) => c.id !== current).map((c) =>
          h('div', { class: 'sk-shared-source', 'data-id': c.id },
            h('label', { class: 'sk-shared-check' }, h('input', { type: 'checkbox', checked: c.on }), h('span', {}, c.name)),
            h('div', { class: 'sk-shared-source-opts' },
              h('label', { class: 'sk-shared-check sk-shared-allday', title: 'All-day events keep their full title' },
                h('input', { type: 'checkbox', checked: c.fullAllDay }), h('span', {}, 'Full title if all-day')),
              h('select', {}, ...model.labels.map((l) => h('option', { value: l, selected: l === c.label }, l)))))));
      };
      rows();
      holder.append(
        field('Copy into', target, 'Events land here. Ones you add to it by hand are never touched.'),
        h('p', { class: 'sk-shared-label' }, 'Copy from'),
        list);
    }
    return section('Calendars', holder);
  }

  function optionsSection() {
    const s = model.settings;
    return section('What to copy',
      h('div', { class: 'sk-shared-row' },
        field('Days back', h('input', { name: 'daysBack', type: 'number', min: '0', max: '365', value: s.daysBack })),
        field('Days ahead', h('input', { name: 'daysForward', type: 'number', min: '1', max: '365', value: s.daysForward }))),
      field('Title', h('select', { name: 'titleMode' },
        h('option', { value: 'label', selected: s.titleMode === 'label' }, 'Just the label (UNI, WORK...)'),
        h('option', { value: 'label+title', selected: s.titleMode === 'label+title' }, 'Label and the original title (UNI: Lecture)')),
        'Only time and title are copied: no description, place, guests or links. Events you declined are skipped. "Full title if all-day" (per calendar above) copies the real title for all-day events.'));
  }

  function render() {
    if (!panel) return;
    const box = h('div', { class: 'sk-shared-box' },
      h('div', { class: 'sk-shared-head' }, h('h2', {}, 'Shared calendar'), h('button', { class: 'sk-shared-btn', type: 'button', onclick: close }, 'Close')),
      h('div', { class: 'sk-shared-body' }, googleSection(), calendarsSection(), optionsSection()),
      h('div', { class: 'sk-shared-foot' },
        h('span', { class: 'sk-shared-msg' }),
        h('span', { class: 'sk-shared-last sk-shared-hint' }, statusText(model.status)),
        h('div', { class: 'sk-shared-row' },
          h('button', { class: 'sk-shared-btn', type: 'button', onclick: () => save() }, 'Save'),
          h('button', { class: 'sk-shared-btn sk-shared-primary', type: 'button', onclick: async () => { if (await save()) { close(); doSync(); } } }, 'Save and sync'))));
    const old = panel.querySelector('.sk-shared-body');
    const scroll = old?.scrollTop ?? 0;
    panel.replaceChildren(box);
    box.querySelector('.sk-shared-body').scrollTop = scroll;
  }

  // Typing in the panel must not trigger Calendar's one-key shortcuts. This runs
  // before the page's own listeners (document_start, window, capture).
  for (const type of ['keydown', 'keypress', 'keyup']) {
    window.addEventListener(type, (e) => {
      if (!panel?.contains(e.target)) return;
      e.stopImmediatePropagation();
      if (type === 'keydown' && e.key === 'Escape') close();
    }, true);
  }

  const mount = () => {
    if (!document.getElementById('sk-shared-bar')) document.documentElement.append(bar);
  };
  mount();
  document.addEventListener('DOMContentLoaded', mount);
})();

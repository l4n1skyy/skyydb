// Background half of the shared-calendar sync: signs in to Google, talks to the Calendar
// API and runs shared-sync.js. The page (shared-ui.js) only sends it messages.
//
// Everything you type in (client id and secret, the tokens, the choices) is kept in
// chrome.storage.local, in this browser profile only, never in a file.
import { sync, defaultTarget, sourceFor, calName, DEFAULTS, LABELS } from './shared-sync.js';

const SCOPES = [
  'https://www.googleapis.com/auth/calendar.events',
  'https://www.googleapis.com/auth/calendar.calendarlist.readonly',
].join(' ');
const API = 'https://www.googleapis.com/calendar/v3';

const get = async (key, fallback) => (await chrome.storage.local.get(key))[key] ?? fallback;
const put = (key, value) => chrome.storage.local.set({ [key]: value });

// ---- sign in -------------------------------------------------------------

const b64url = (bytes) => btoa(String.fromCharCode(...new Uint8Array(bytes)))
  .replaceAll('+', '-').replaceAll('/', '_').replace(/=+$/, '');

async function tokenRequest(settings, params) {
  const reply = await fetch('https://oauth2.googleapis.com/token', {
    method: 'POST',
    body: new URLSearchParams({ client_id: settings.clientId, client_secret: settings.clientSecret, ...params }),
  });
  const data = await reply.json();
  if (!reply.ok) throw Object.assign(new Error(data.error_description || data.error || 'Sign-in failed'), { code: data.error });
  return data;
}

async function connect() {
  const settings = await get('shared', {});
  if (!settings.clientId || !settings.clientSecret) throw new Error('Fill in the client id and secret first.');

  const verifier = b64url(crypto.getRandomValues(new Uint8Array(48)));
  const challenge = b64url(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(verifier)));
  const redirect = chrome.identity.getRedirectURL();
  const url = 'https://accounts.google.com/o/oauth2/v2/auth?' + new URLSearchParams({
    client_id: settings.clientId,
    redirect_uri: redirect,
    response_type: 'code',
    scope: SCOPES,
    code_challenge: challenge,
    code_challenge_method: 'S256',
    access_type: 'offline',
    prompt: 'consent', // without it Google only hands out a refresh token the first time
  });

  const back = await chrome.identity.launchWebAuthFlow({ url, interactive: true });
  const found = new URL(back).searchParams;
  if (found.get('error')) throw new Error(`Google said: ${found.get('error')}`);
  const code = found.get('code');
  if (!code) throw new Error('Google sent no code back.');

  const data = await tokenRequest(settings, {
    code, code_verifier: verifier, grant_type: 'authorization_code', redirect_uri: redirect,
  });
  await put('sharedAuth', {
    refresh: data.refresh_token,
    access: data.access_token,
    expires: Date.now() + data.expires_in * 1000 - 60000,
  });
}

async function accessToken() {
  const auth = await get('sharedAuth');
  if (!auth?.refresh) throw Object.assign(new Error('Not connected to Google.'), { code: 'not_connected' });
  if (auth.access && auth.expires > Date.now()) return auth.access;
  const settings = await get('shared', {});
  try {
    const data = await tokenRequest(settings, { refresh_token: auth.refresh, grant_type: 'refresh_token' });
    await put('sharedAuth', { ...auth, access: data.access_token, expires: Date.now() + data.expires_in * 1000 - 60000 });
    return data.access_token;
  } catch (error) {
    if (error.code === 'invalid_grant') {
      await chrome.storage.local.remove('sharedAuth');
      throw Object.assign(new Error('Google signed you out (a test-mode app expires after 7 days). Connect again.'), { code: 'not_connected' });
    }
    throw error;
  }
}

// ---- the Calendar API ----------------------------------------------------

async function call(method, path, { query, body } = {}) {
  const url = `${API}${path}${query ? '?' + new URLSearchParams(query) : ''}`;
  for (let attempt = 0; ; attempt++) {
    const reply = await fetch(url, {
      method,
      headers: { Authorization: `Bearer ${await accessToken()}`, ...(body ? { 'Content-Type': 'application/json' } : {}) },
      body: body ? JSON.stringify(body) : undefined,
    });
    if (reply.status === 204) return null;
    const text = await reply.text();
    const data = text ? JSON.parse(text) : null;
    if (reply.ok) return data;
    const reason = data?.error?.errors?.[0]?.reason;
    const busy = reply.status === 429 || reply.status >= 500 || ['rateLimitExceeded', 'userRateLimitExceeded'].includes(reason);
    if (busy && attempt < 5) {
      await new Promise((done) => setTimeout(done, 500 * 2 ** attempt));
      continue;
    }
    // a copy someone already deleted by hand while a sync ran
    if (method === 'DELETE' && (reply.status === 404 || reply.status === 410)) return null;
    throw new Error(data?.error?.message || `Google answered ${reply.status}`);
  }
}

const enc = encodeURIComponent;

const api = {
  async calendars() {
    const out = [];
    let pageToken;
    do {
      const page = await call('GET', '/users/me/calendarList', { query: { showHidden: 'true', minAccessRole: 'reader', ...(pageToken && { pageToken }) } });
      out.push(...page.items);
      pageToken = page.nextPageToken;
    } while (pageToken);
    return out;
  },
  async events(calId, { timeMin, timeMax, singleEvents }) {
    const out = [];
    let pageToken;
    do {
      const page = await call('GET', `/calendars/${enc(calId)}/events`, {
        query: {
          timeMin, timeMax, singleEvents: String(singleEvents), maxResults: '2500', showDeleted: 'false',
          // everything comes back, so a field Google adds later (custom colour labels) is seen
          ...(pageToken && { pageToken }),
        },
      });
      out.push(...page.items);
      pageToken = page.nextPageToken;
    } while (pageToken);
    return out;
  },
  insert: (calId, body) => call('POST', `/calendars/${enc(calId)}/events`, { body }),
  patch: (calId, id, body) => call('PATCH', `/calendars/${enc(calId)}/events/${enc(id)}`, { body }),
  remove: (calId, id) => call('DELETE', `/calendars/${enc(calId)}/events/${enc(id)}`),
};

// ---- what the page can ask ----------------------------------------------

let running = null;

async function runSync() {
  if (running) return running; // a second press while one runs joins it
  running = (async () => {
    try {
      const summary = await sync(api, await get('shared', {}));
      await put('sharedStatus', { at: Date.now(), summary });
      return summary;
    } catch (error) {
      await put('sharedStatus', { at: Date.now(), error: error.message });
      throw error;
    } finally {
      running = null;
    }
  })();
  return running;
}

// What the settings panel shows. The secret itself never goes back to the page.
async function state() {
  const settings = await get('shared', {});
  const { clientSecret, ...rest } = settings;
  const connected = !!(await get('sharedAuth'))?.refresh;
  return {
    settings: { ...DEFAULTS, ...rest, hasSecret: !!clientSecret },
    connected,
    status: await get('sharedStatus'),
    redirect: chrome.identity.getRedirectURL(),
    labels: LABELS,
    syncing: !!running,
  };
}

async function calendarChoices() {
  const settings = await get('shared', {});
  const calendars = await api.calendars();
  return {
    target: settings.target || defaultTarget(calendars),
    calendars: calendars.map((c) => ({
      id: c.id,
      name: calName(c),
      writable: ['owner', 'writer'].includes(c.accessRole),
      ...sourceFor(c, settings.sources),
    })),
  };
}

async function save(patch) {
  const now = await get('shared', {});
  const next = { ...now, ...patch };
  // an empty secret box means "keep the saved one"
  if (!patch.clientSecret) next.clientSecret = now.clientSecret;
  await put('shared', next);
}

const handlers = {
  'shared:state': () => state(),
  'shared:calendars': () => calendarChoices(),
  'shared:save': ({ patch }) => save(patch),
  'shared:connect': async ({ patch }) => { if (patch) await save(patch); await connect(); },
  'shared:disconnect': () => chrome.storage.local.remove('sharedAuth'),
  'shared:sync': () => runSync(),
};

chrome.runtime.onMessage.addListener((message, _sender, reply) => {
  const handler = handlers[message?.type];
  if (!handler) return false;
  handler(message).then(
    (data) => reply({ ok: true, data }),
    (error) => reply({ ok: false, error: error.message, code: error.code }),
  );
  return true; // the answer comes later
});

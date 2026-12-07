// Puts the styles on the page. The CSS is re-read every few seconds, so a
// change to palette.css shows without a reload.
const app = location.hostname === 'calendar.google.com' ? 'calendar' : 'todoist';
const files = ['palette.css', 'pixel.css', `${app}.css`, ...(app === 'calendar' ? ['shared.css'] : [])];
const style = document.createElement('style');
style.id = 'skyyskin';
let last = '';

async function load() {
  try {
    const parts = await Promise.all(files.map(async (file) => {
      const reply = await fetch(chrome.runtime.getURL(file), { cache: 'no-store' });
      return reply.text();
    }));
    const css = parts.join('\n');
    if (css !== last) style.textContent = last = css;
    // last in the document, so it comes after the page's own styles
    const root = document.documentElement;
    if (root.lastElementChild !== style) root.append(style);
  } catch {
    // the extension was reloaded: this page keeps the look it has
  }
}

load();
document.addEventListener('DOMContentLoaded', load);
setInterval(load, 3000);

// Calendar is week view only: any other view (a stray d or m key, an old
// default) goes back to the week of the same date.
if (app === 'calendar') {
  const other = /\/r\/(day|month|year|agenda|customday|customweek)(?=\/|$)/;
  setInterval(() => {
    if (other.test(location.pathname)) {
      location.replace(location.pathname.replace(other, '/r/week') + location.search);
    }
  }, 400);
}

// An event given its own colour is filled with it. Google only says which ones
// those are in the chip's screen-reader text ("..., colour: Banana, ..."), so
// they get marked here, with whether the fill is light enough for dark text.
// calendar.css leaves marked chips the colour Google painted them.
if (app === 'calendar') {
  const light = (rgb) => {
    const [r, g, b] = rgb.match(/\d+/g).map((v) => {
      const c = v / 255;
      return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.15;
  };

  const mark = () => {
    for (const chip of document.querySelectorAll('[data-eventchip]')) {
      // timed events carry the fill themselves, all-day ones on a child
      const face = chip.matches('[role="button"]') ? chip : chip.querySelector(':scope > [role="button"]');
      const fill = face?.style.backgroundColor;
      const own = fill?.startsWith('rgb(') && /, colou?r: /i.test(chip.textContent);
      const want = own ? (light(fill) ? 'light' : 'dark') : null;
      if (chip.getAttribute('data-sk-own') === want) continue;
      if (want) chip.setAttribute('data-sk-own', want);
      else chip.removeAttribute('data-sk-own');
    }
  };

  let queued = false;
  new MutationObserver(() => {
    if (queued) return;
    queued = true;
    requestAnimationFrame(() => { queued = false; mark(); });
  }).observe(document, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ['style'] });
}

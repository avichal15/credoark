/**
 * Credoark verification harness — v12.
 *
 * Usage:  node scripts/verify-credoark-v12.mjs <mode>
 * Runs inside ego-browser (real Chromium) against the dev server.
 *
 * Modes:
 *   clients-filled          -> CLIENTS_FILLED_OK
 *   work-desktop-glass      -> WORK_DESKTOP_GLASS_OK
 *   work-mobile-scrub       -> WORK_MOBILE_SCRUB_OK
 *   services-mobile-scrub   -> SERVICES_MOBILE_SCRUB_OK
 *   enquiry-centred         -> ENQUIRY_CENTRED_OK
 *   no-ember-eyebrows       -> NO_EMBER_EYEBROWS_OK
 *   cross-viewport-geometry -> CROSS_VIEWPORT_GEOMETRY_OK
 *
 * Viewport truth: ego-browser runs at 0.9 browser zoom, so a desktop viewport of
 * W x H must be emulated as round(W*0.9) x round(H*0.9). Mobile emulation ignores
 * the zoom, so mobile passes through unchanged. Every run reads innerWidth /
 * innerHeight back and fails if they do not match the requested size.
 *
 * NOTE: the injected script is a string, so it contains no regex literals with
 * backslash escapes — colours and transforms are parsed with plain string ops.
 * That keeps the escaping flat and syntax-checkable.
 */
import { spawnSync } from 'node:child_process';
import { mkdirSync } from 'node:fs';

const EGO = 'C:\\Users\\avich\\.local\\share\\ego\\active_version_dir\\ego-browser.exe';
const URL = 'http://127.0.0.1:5199/';
const SHOT_DIR = 'C:/credoark/.verify-v12';
const mode = process.argv[2];

const TOKENS = {
  'clients-filled': 'CLIENTS_FILLED_OK',
  'clients-nameonly': 'CLIENTS_NAMEONLY_OK',
  'work-desktop-glass': 'WORK_DESKTOP_GLASS_OK',
  'work-mobile-scrub': 'WORK_MOBILE_SCRUB_OK',
  'services-mobile-scrub': 'SERVICES_MOBILE_SCRUB_OK',
  'enquiry-centred': 'ENQUIRY_CENTRED_OK',
  'no-ember-eyebrows': 'NO_EMBER_EYEBROWS_OK',
  'cross-viewport-geometry': 'CROSS_VIEWPORT_GEOMETRY_OK',
};

if (!TOKENS[mode]) {
  console.error(`usage: node scripts/verify-credoark-v12.mjs <${Object.keys(TOKENS).join('|')}>`);
  process.exit(2);
}

mkdirSync(SHOT_DIR, { recursive: true });

const token = TOKENS[mode];
const script = buildScript(mode, token);

if (process.env.CREDOARK_DEBUG_GEN) {
  const { writeFileSync } = await import('node:fs');
  writeFileSync(`${SHOT_DIR}/gen-${mode}.mjs`, script, 'utf8');
  console.log(`wrote ${SHOT_DIR}/gen-${mode}.mjs`);
  process.exit(0);
}

let out = '';
let exitCode = 0;
const run = spawnSync(EGO, ['nodejs', '-e', script], {
  encoding: 'utf8',
  maxBuffer: 64 * 1024 * 1024,
});
// ego-browser writes its script output to stderr, so both streams are scanned.
out = `${run.stdout || ''}\n${run.stderr || ''}`;
exitCode = run.status ?? 1;

const failMatch = out.match(/VERIFY_FAIL:([A-Z_]+):([\s\S]*?)(?:\n|$)/);
if (failMatch) {
  console.error(`FAIL ${failMatch[1]}`);
  console.error(failMatch[2].slice(0, 4000));
  process.exit(1);
}
if (out.includes(token)) {
  console.log(token);
  const detail = out.match(/VERIFY_DETAIL:([\s\S]*?)(?:\n|$)/);
  if (detail) console.log(detail[1].slice(0, 6000));
  process.exit(0);
}
console.error(`FAIL: no result token emitted (exit ${exitCode})`);
console.error(out.slice(-5000));
process.exit(1);

function buildScript(m, tok) {
  return `
const fs = await import('node:fs');
const URL = ${JSON.stringify(URL)};
const SHOT = ${JSON.stringify(SHOT_DIR)};
const MODE = ${JSON.stringify(m)};
const task = await taskSpace('verify v12 ' + MODE);
const page = await task.newPage();

function fail(tag, detail) {
  console.log('VERIFY_FAIL:' + tag + ':' + (typeof detail === 'string' ? detail : JSON.stringify(detail)));
}
function ok(detail) {
  console.log(${JSON.stringify(tok)});
  console.log('VERIFY_DETAIL:' + JSON.stringify(detail));
}
async function snap(name) {
  const r = await page.cdp('Page.captureScreenshot', { format: 'png', fromSurface: true });
  fs.writeFileSync(SHOT + '/' + name, Buffer.from(r.data, 'base64'));
}

// ---- colour / transform parsing, no regex literals --------------------------
const HELPERS = function () {
  window.__rgba = function (s) {
    if (!s) return null;
    const i = s.indexOf('(');
    if (i < 0) return null;
    const parts = s.slice(i + 1, s.lastIndexOf(')')).split(',');
    const nums = parts.map(function (v) { return parseFloat(v); });
    if (nums.length < 3 || nums.some(function (v) { return isNaN(v); })) return null;
    return { r: nums[0], g: nums[1], b: nums[2], a: nums.length > 3 ? nums[3] : 1 };
  };
  window.__isEmber = function (s) {
    const c = window.__rgba(s);
    if (!c) return false;
    return c.r > 150 && c.r > c.g + 45 && c.r > c.b + 55;
  };
  window.__tx = function (t) {
    if (!t || t === 'none') return 0;
    // Handles both computed form "matrix(...)"/"matrix3d(...)" and inline form
    // "translate3d(-160px, 0px, 0px)" / "translate(-1106px, 0px)".
    const i = t.indexOf('matrix');
    const j = t.indexOf('translate');
    const start = i >= 0 ? i : j;
    if (start < 0) return 0;
    const open = t.indexOf('(', start);
    const close = t.indexOf(')', open);
    const nums = t.slice(open + 1, close).split(',').map(function (v) { return parseFloat(v); });
    if (i >= 0) return nums.length === 16 ? nums[12] : nums[4];
    return nums[0] || 0;
  };
  window.__isHidden = function (el) {
    let cur = el;
    while (cur) {
      const cs = getComputedStyle(cur);
      if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) return true;
      if (cur === document.body) break;
      cur = cur.parentElement;
    }
    return false;
  };
  window.__scanEmber = function () {
    const hits = [];
    const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    let n;
    while ((n = walk.nextNode())) {
      const t = n.textContent.trim();
      if (!t) continue;
      const el = n.parentElement;
      if (!el) continue;
      if (window.__isHidden(el)) continue;
      const cs = getComputedStyle(el);
      if (!window.__isEmber(cs.color)) continue;
      const box = el.getBoundingClientRect();
      if (box.width === 0 || box.height === 0) continue;
      const sec = el.closest('section');
      hits.push({
        text: t.slice(0, 60),
        fs: parseFloat(cs.fontSize),
        cls: String(el.className || el.tagName).slice(0, 50),
        sec: sec ? sec.id : '(none)',
      });
    }
    return hits;
  };
};

// ---- viewport helper -------------------------------------------------------
async function setViewport(w, h, mobile) {
  if (mobile) {
    await page.cdp('Emulation.setDeviceMetricsOverride', { width: w, height: h, screenWidth: w, screenHeight: h, deviceScaleFactor: 2, mobile: true });
    await page.cdp('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 });
  } else {
    const ew = Math.round(w * 0.9), eh = Math.round(h * 0.9);
    await page.cdp('Emulation.setDeviceMetricsOverride', { width: ew, height: eh, screenWidth: ew, screenHeight: eh, deviceScaleFactor: 1, mobile: false });
  }
  await page.evaluate(() => window.dispatchEvent(new Event('resize')));
  await page.waitForTimeout(3400);
  return page.evaluate(() => ({ w: innerWidth, h: innerHeight }));
}

const scrollToId = (id) => page.evaluate(
  (sid) => { const el = document.getElementById(sid); if (el) window.scrollTo({ top: el.getBoundingClientRect().top + scrollY, behavior: 'instant' }); },
  id,
);

await page.goto(URL, { waitUntil: 'load', timeout: 45000 });
await page.waitForTimeout(7200);
await page.evaluate(HELPERS);

// =========================== clients-filled ================================
if (MODE === 'clients-filled') {
  const vp = await setViewport(1366, 660, false);
  if (vp.w !== 1366 || vp.h !== 660) { fail('VIEWPORT', vp); await task.finish({ keep: [] }); }
  else {
    await scrollToId('clients');
    await page.waitForTimeout(1800);
    const desk = await page.evaluate(() => {
      const cells = [...document.querySelectorAll('#clients .client-dozfx-cell')];
      const grid = document.querySelector('#clients .clients-spotlight-grid');
      const hidden = cells.filter((c) => getComputedStyle(c).display === 'none').length;
      const missingCap = cells.filter((c) => {
        const cap = c.querySelector('.client-dozfx-work');
        return !cap || !cap.textContent.trim();
      }).length;
      return {
        vpW: innerWidth, vpH: innerHeight,
        cols: grid ? getComputedStyle(grid).gridTemplateColumns.split(' ').filter(Boolean).length : 0,
        cellCount: cells.length,
        hidden, missingCap,
        reserved: (document.querySelector('#clients').innerText || '').toLowerCase().indexOf('reserved') >= 0,
        overflow: document.documentElement.scrollWidth > innerWidth + 1,
        names: cells.map((c) => (c.querySelector('.client-dozfx-name') || {}).textContent || ''),
      };
    });
    const emberDesk = await page.evaluate(() => window.__scanEmber().filter((e) => e.sec === 'clients'));
    await snap('v12-clients-desktop-1366x660.png');

    await setViewport(390, 844, true);
    await scrollToId('clients');
    await page.waitForTimeout(1700);
    const mob = await page.evaluate(() => {
      const cells = [...document.querySelectorAll('#clients .client-dozfx-cell')];
      const grid = document.querySelector('#clients .clients-spotlight-grid');
      return {
        vpW: innerWidth,
        cols: getComputedStyle(grid).gridTemplateColumns.split(' ').filter(Boolean).length,
        visible: cells.filter((c) => getComputedStyle(c).display !== 'none' && c.getBoundingClientRect().height > 0).length,
        reserved: (document.querySelector('#clients').innerText || '').toLowerCase().indexOf('reserved') >= 0,
        overflow: document.documentElement.scrollWidth > innerWidth + 1,
      };
    });
    const emberMob = await page.evaluate(() => window.__scanEmber().filter((e) => e.sec === 'clients'));
    await snap('v12-clients-mobile-390x844.png');

    const checks = {
      deskCols6: desk.cols === 6,
      deskCells24: desk.cellCount === 24,
      deskNoneHidden: desk.hidden === 0,
      allHaveCaption: desk.missingCap === 0,
      deskNoReserved: desk.reserved === false,
      deskNoOverflow: desk.overflow === false,
      deskNoEmber: emberDesk.length === 0,
      mobCols3: mob.cols === 3,
      mobVisible24: mob.visible === 24,
      mobNoReserved: mob.reserved === false,
      mobNoOverflow: mob.overflow === false,
      mobNoEmber: emberMob.length === 0,
    };
    const failed = Object.keys(checks).filter((k) => !checks[k]);
    if (failed.length) fail('CLIENTS', { failed, desk, mob, emberDesk, emberMob });
    else ok({ desk, mob, emberDesk: 0, emberMob: 0 });
  }
  await task.finish({ keep: [] });
}

// =========================== clients-nameonly ==============================
// The roster reads as a client wall: logo + name, nothing else. Every cell must
// render exactly one text node (the company name) and no sector caption.
if (MODE === 'clients-nameonly') {
  const vp = await setViewport(1366, 660, false);
  if (vp.w !== 1366 || vp.h !== 660) { fail('VIEWPORT', vp); await task.finish({ keep: [] }); }
  else {
    await scrollToId('clients');
    await page.waitForTimeout(1800);
    const desk = await page.evaluate(() => {
      const cells = [...document.querySelectorAll('#clients .client-dozfx-cell')];
      const grid = document.querySelector('#clients .clients-spotlight-grid');
      const badText = cells.map((c) => ({
        count: [...c.querySelectorAll('*')].filter((el) => el.children.length === 0 && el.textContent.trim()).length,
        texts: [...c.querySelectorAll('*')].filter((el) => el.children.length === 0 && el.textContent.trim()).map((el) => el.textContent.trim()),
      }));
      return {
        vpW: innerWidth, vpH: innerHeight,
        cols: grid ? getComputedStyle(grid).gridTemplateColumns.split(' ').filter(Boolean).length : 0,
        cellCount: cells.length,
        workNodes: document.querySelectorAll('#clients .client-dozfx-work').length,
        cellsWithoutExactlyOneText: badText.filter((b) => b.count !== 1).length,
        sampleTexts: badText.slice(0, 3).map((b) => b.texts),
        noLogo: cells.filter((c) => !c.querySelector('.client-dozfx-svg, .client-dozfx-logo-stage svg, .client-dozfx-logo-stage img')).length,
        reserved: (document.querySelector('#clients').innerText || '').toLowerCase().indexOf('reserved') >= 0,
        overflow: document.documentElement.scrollWidth > innerWidth + 1,
      };
    });
    const emberDesk = await page.evaluate(() => window.__scanEmber().filter((e) => e.sec === 'clients'));
    await snap('v12-clients-nameonly-desk.png');

    await setViewport(390, 844, true);
    await scrollToId('clients');
    await page.waitForTimeout(1700);
    const mob = await page.evaluate(() => {
      const cells = [...document.querySelectorAll('#clients .client-dozfx-cell')];
      const grid = document.querySelector('#clients .clients-spotlight-grid');
      const badText = cells.map((c) => [...c.querySelectorAll('*')].filter((el) => el.children.length === 0 && el.textContent.trim()).length);
      return {
        vpW: innerWidth,
        cols: getComputedStyle(grid).gridTemplateColumns.split(' ').filter(Boolean).length,
        cellCount: cells.length,
        visible: cells.filter((c) => getComputedStyle(c).display !== 'none' && c.getBoundingClientRect().height > 0).length,
        workNodes: document.querySelectorAll('#clients .client-dozfx-work').length,
        cellsWithoutExactlyOneText: badText.filter((n) => n !== 1).length,
        noLogo: cells.filter((c) => !c.querySelector('.client-dozfx-svg, .client-dozfx-logo-stage svg, .client-dozfx-logo-stage img')).length,
        reserved: (document.querySelector('#clients').innerText || '').toLowerCase().indexOf('reserved') >= 0,
        overflow: document.documentElement.scrollWidth > innerWidth + 1,
      };
    });
    const emberMob = await page.evaluate(() => window.__scanEmber().filter((e) => e.sec === 'clients'));
    await snap('v12-clients-nameonly-mob.png');

    const checks = {
      deskCols6: desk.cols === 6,
      deskCells24: desk.cellCount === 24,
      deskZeroCaptions: desk.workNodes === 0,
      deskOneTextPerCell: desk.cellsWithoutExactlyOneText === 0,
      deskAllHaveLogo: desk.noLogo === 0,
      deskNoReserved: desk.reserved === false,
      deskNoOverflow: desk.overflow === false,
      deskNoEmber: emberDesk.length === 0,
      mobCols3: mob.cols === 3,
      mobVisible24: mob.visible === 24,
      mobZeroCaptions: mob.workNodes === 0,
      mobOneTextPerCell: mob.cellsWithoutExactlyOneText === 0,
      mobAllHaveLogo: mob.noLogo === 0,
      mobNoReserved: mob.reserved === false,
      mobNoOverflow: mob.overflow === false,
      mobNoEmber: emberMob.length === 0,
    };
    const failed = Object.keys(checks).filter((k) => !checks[k]);
    if (failed.length) fail('CLIENTS_NAMEONLY', { failed, desk, mob, emberDesk, emberMob });
    else ok({ desk, mob, emberDesk: 0, emberMob: 0 });
  }
  await task.finish({ keep: [] });
}

// ========================= work-desktop-glass ==============================
if (MODE === 'work-desktop-glass') {
  const results = {};
  for (const pair of [[1366, 660], [1120, 580]]) {
    const w = pair[0], h = pair[1];
    const vp = await setViewport(w, h, false);
    if (vp.w !== w || vp.h !== h) { fail('VIEWPORT', { want: pair, got: vp }); results.__abort = true; break; }
    await scrollToId('work');
    await page.waitForTimeout(2000);
    results[w + 'x' + h] = await page.evaluate(() => {
      const stage = document.querySelector('.projects-mandelo-stage');
      const sr = stage.getBoundingClientRect();
      const cards = [...document.querySelectorAll('.mandelo-poster-card')].map((c) => {
        const cs = getComputedStyle(c);
        const b = c.getBoundingClientRect();
        const col = window.__rgba(cs.backgroundColor);
        return {
          title: (c.querySelector('.mandelo-poster-title') || {}).textContent || '',
          bg: cs.backgroundColor,
          alpha: col ? col.a : 1,
          backdrop: cs.backdropFilter,
          chips: c.querySelectorAll('.mandelo-poster-tag-chip').length,
          sector: !!c.querySelector('.mandelo-poster-sector'),
          clipped: b.top < sr.top - 1 || b.bottom > sr.bottom + 1,
          bottomOverflow: Math.round(b.bottom - sr.bottom),
        };
      });
      const textClipped = [...document.querySelectorAll('.projects-mandelo-stage *')]
        .filter((el) => el.children.length === 0 && el.textContent.trim())
        .filter((el) => {
          if (window.__isHidden(el)) return false;
          const b = el.getBoundingClientRect();
          return b.height > 0 && (b.bottom > sr.bottom + 1 || b.top < sr.top - 1);
        }).length;
      return { stageH: Math.round(sr.height), cards, textClipped, counter: ((document.querySelector('.projects-mandelo-counter') || {}).textContent || '') };
    });
  }
  await snap('v12-work-desktop.png');
  const bad = [];
  if (results.__abort) bad.push('viewport');
  for (const key of Object.keys(results)) {
    if (key === '__abort') continue;
    const r = results[key];
    if (r.cards.length !== 4) bad.push(key + ':cardCount=' + r.cards.length);
    for (const c of r.cards) {
      if (!(c.alpha < 0.95)) bad.push(key + ':' + c.title + ':opaque(' + c.bg + ')');
      if (!c.backdrop || c.backdrop === 'none') bad.push(key + ':' + c.title + ':noBackdropFilter');
      if (c.chips < 2) bad.push(key + ':' + c.title + ':chips=' + c.chips);
      if (c.sector) bad.push(key + ':' + c.title + ':sectorLinePresent');
      if (c.clipped) bad.push(key + ':' + c.title + ':clipped(' + c.bottomOverflow + 'px)');
    }
    if (r.textClipped !== 0) bad.push(key + ':textClipped=' + r.textClipped);
  }
  if (bad.length) fail('WORK_DESKTOP', { bad, results });
  else ok(results);
  await task.finish({ keep: [] });
}

// ========================== work-mobile-scrub ==============================
if (MODE === 'work-mobile-scrub') {
  const vp = await setViewport(390, 844, true);
  if (vp.w !== 390 || vp.h !== 844) { fail('VIEWPORT', vp); await task.finish({ keep: [] }); }
  else {
    const geom = await page.evaluate(() => {
      const p = document.getElementById('work');
      return { top: Math.round(p.getBoundingClientRect().top + scrollY), h: Math.round(p.offsetHeight) };
    });
    const read = () => page.evaluate(() => {
      const rail = document.querySelector('.projects-mandelo-rail');
      const dots = [...document.querySelectorAll('.projects-mobile-dot')];
      const focusedEl = document.querySelector('.mandelo-poster-card.is-focused .mandelo-poster-title');
      return {
        x: Math.round(window.__tx(rail ? rail.style.transform : 'none') * 100) / 100,
        counter: (((document.querySelector('.projects-mandelo-counter') || {}).textContent) || '').trim(),
        dotActive: dots.findIndex((d) => d.classList.contains('is-active')),
        focused: focusedEl ? focusedEl.textContent.trim() : null,
      };
    });
    await page.evaluate((y) => window.scrollTo({ top: y, behavior: 'instant' }), geom.top);
    await page.waitForTimeout(1600);
    const pre = await read();
    const samples = [];
    for (let i = 1; i <= 10; i++) {
      await page.evaluate((y) => window.scrollTo({ top: y, behavior: 'instant' }), geom.top + Math.round((geom.h * i) / 10));
      await page.waitForTimeout(440);
      samples.push(await read());
    }
    await snap('v12-work-mobile-scrub.png');
    const counters = [pre.counter].concat(samples.map((s) => s.counter));
    const dots = [pre.dotActive].concat(samples.map((s) => s.dotActive));
    const xs = [pre.x].concat(samples.map((s) => s.x));
    const uniqCounters = [...new Set(counters)];
    const uniqDots = [...new Set(dots)];
    const monotonic = xs.every((v, i) => i === 0 || v <= xs[i - 1] + 2);
    const checks = {
      startsAt01: pre.counter === '01 / 04',
      reaches04: uniqCounters.indexOf('04 / 04') >= 0,
      dotGoes0to3: Math.min.apply(null, uniqDots) === 0 && Math.max.apply(null, uniqDots) === 3,
      monotonic,
      moved: Math.abs(xs[xs.length - 1] - xs[0]) > 200,
    };
    const failed = Object.keys(checks).filter((k) => !checks[k]);
    if (failed.length) fail('WORK_MOBILE_SCRUB', { failed, geom, pre, uniqCounters, uniqDots, xs, checks });
    else ok({ geom, pre, uniqCounters, uniqDots, xs, checks });
  }
  await task.finish({ keep: [] });
}

// ======================== services-mobile-scrub ============================
if (MODE === 'services-mobile-scrub') {
  const vp = await setViewport(390, 844, true);
  if (vp.w !== 390 || vp.h !== 844) { fail('VIEWPORT', vp); await task.finish({ keep: [] }); }
  else {
    const geom = await page.evaluate(() => {
      const s = document.getElementById('services');
      return { top: Math.round(s.getBoundingClientRect().top + scrollY), h: Math.round(s.offsetHeight) };
    });
    const read = () => page.evaluate(() => {
      const tabs = [...document.querySelectorAll('.services-mobile-tab')];
      const h3 = document.querySelector('.services-mobile-theater h3');
      return {
        active: tabs.findIndex((t) => t.classList.contains('is-selected')),
        title: h3 ? h3.textContent.trim() : null,
      };
    });
    await page.evaluate((y) => window.scrollTo({ top: y, behavior: 'instant' }), geom.top);
    await page.waitForTimeout(1600);
    const pre = await read();
    const samples = [];
    for (let i = 1; i <= 10; i++) {
      await page.evaluate((y) => window.scrollTo({ top: y, behavior: 'instant' }), geom.top + Math.round((geom.h * i) / 10));
      await page.waitForTimeout(480);
      samples.push(await read());
    }
    await page.evaluate((y) => window.scrollTo({ top: y, behavior: 'instant' }), geom.top);
    await page.waitForTimeout(1000);
    const clip = await page.evaluate(() => {
      const stage = document.querySelector('.services-sticky-stage') || document.querySelector('.services-theater-stage');
      const sr = stage.getBoundingClientRect();
      const clipped = [...document.querySelectorAll('.services-mobile-theater *')]
        .filter((el) => el.children.length === 0 && el.textContent.trim())
        .filter((el) => {
          if (window.__isHidden(el)) return false;
          const b = el.getBoundingClientRect();
          return b.height > 0 && (b.bottom > sr.bottom + 1 || b.top < sr.top - 1);
        })
        .map((el) => ({ t: el.textContent.trim().slice(0, 40), bottom: Math.round(el.getBoundingClientRect().bottom) }));
      return { stageTop: Math.round(sr.top), stageBottom: Math.round(sr.bottom), vh: innerHeight, clipped, overflow: document.documentElement.scrollWidth > innerWidth + 1 };
    });
    const ember = await page.evaluate(() => window.__scanEmber().filter((e) => e.sec === 'services'));
    await snap('v12-services-mobile-scrub.png');
    const seq = [pre.active].concat(samples.map((s) => s.active));
    const seen = [...new Set(seq)];
    const checks = {
      tallEnough: geom.h > 2 * 844,
      startsAt0: pre.active === 0,
      allFour: [0, 1, 2, 3].every((i) => seen.indexOf(i) >= 0),
      noClip: clip.clipped.length === 0,
      noOverflow: clip.overflow === false,
      noEmber: ember.length === 0,
    };
    const failed = Object.keys(checks).filter((k) => !checks[k]);
    if (failed.length) fail('SERVICES_MOBILE', { failed, geom, pre, seq, seen, clip, ember });
    else ok({ geom, pre, seq, seen, clip, ember: 0 });
  }
  await task.finish({ keep: [] });
}

// =========================== enquiry-centred ==============================
if (MODE === 'enquiry-centred') {
  const results = {};
  for (const t of [[1366, 660, false], [390, 844, true]]) {
    const vp = await setViewport(t[0], t[1], t[2]);
    if (vp.w !== t[0] || vp.h !== t[1]) { results.__abort = { want: t, got: vp }; break; }
    await scrollToId('enquiry');
    await page.waitForTimeout(2000);
    results[t[0] + 'x' + t[1]] = await page.evaluate(() => {
      const grid = document.querySelector('.averlo-booking-grid');
      const card = document.querySelector('#enquiry [class*="wizard"]') || (grid ? grid.firstElementChild : null);
      const cr = card ? card.getBoundingClientRect() : null;
      const manifesto = document.querySelector('.enquiry-manifesto');
      const manVisible = manifesto ? getComputedStyle(manifesto).display !== 'none' && manifesto.getBoundingClientRect().height > 0 : false;
      let leftText = 0;
      if (cr) {
        const walk = document.createTreeWalker(document.getElementById('enquiry'), NodeFilter.SHOW_TEXT);
        let n;
        while ((n = walk.nextNode())) {
          const t2 = n.textContent.trim();
          if (!t2) continue;
          const el = n.parentElement;
          if (!el) continue;
          if (window.__isHidden(el)) continue;
          if (el.closest('.sr-only')) continue;
          const b = el.getBoundingClientRect();
          if (b.width === 0 || b.height === 0) continue;
          if (b.bottom < 0 || b.top > innerHeight) continue;
          if (b.right < cr.left - 4) leftText++;
        }
      }
      return {
        vpW: innerWidth, vpH: innerHeight,
        cols: grid ? getComputedStyle(grid).gridTemplateColumns.split(' ').filter(Boolean).length : 0,
        card: cr ? { x: Math.round(cr.x), w: Math.round(cr.width), h: Math.round(cr.height), cx: Math.round(cr.x + cr.width / 2) } : null,
        vpCx: Math.round(innerWidth / 2),
        manifestoVisible: manVisible,
        leftText,
        overflow: document.documentElement.scrollWidth > innerWidth + 1,
        headingPresent: !!document.getElementById('enquiry-heading'),
      };
    });
    results[t[0] + 'x' + t[1]].ember = (await page.evaluate(() => window.__scanEmber())).filter((e) => e.sec === 'enquiry');
  }
  await snap('v12-enquiry.png');
  const bad = [];
  if (results.__abort) bad.push('viewport');
  for (const key of Object.keys(results)) {
    if (key === '__abort') continue;
    const r = results[key];
    if (r.manifestoVisible) bad.push(key + ':leftColumnVisible');
    if (r.leftText !== 0) bad.push(key + ':textLeftOfWizard=' + r.leftText);
    if (!r.card) bad.push(key + ':noWizard');
    else if (Math.abs(r.card.cx - r.vpCx) > 6) bad.push(key + ':offCentre(' + (r.card.cx - r.vpCx) + 'px)');
    if (r.overflow) bad.push(key + ':overflow');
    if (r.ember.length) bad.push(key + ':emberText=' + JSON.stringify(r.ember.slice(0, 3)));
    if (r.cols > 1) bad.push(key + ':multiColumn(' + r.cols + ')');
  }
  if (bad.length) fail('ENQUIRY', { bad, results });
  else ok(results);
  await task.finish({ keep: [] });
}

// ========================== no-ember-eyebrows =============================
if (MODE === 'no-ember-eyebrows') {
  const vp = await setViewport(1366, 660, false);
  if (vp.w !== 1366 || vp.h !== 660) { fail('VIEWPORT', vp); await task.finish({ keep: [] }); }
  else {
    await page.evaluate(() => window.scrollTo({ top: document.documentElement.scrollHeight, behavior: 'instant' }));
    await page.waitForTimeout(2800);
    const atBottom = await page.evaluate(() => window.__scanEmber());
    await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' }));
    await page.waitForTimeout(1800);
    const atTop = await page.evaluate(() => window.__scanEmber());
    const all = atTop.concat(atBottom);
    const seen = {};
    const dedup = [];
    for (const e of all) {
      const k = e.text + '|' + e.fs + '|' + e.sec;
      if (seen[k]) continue;
      seen[k] = 1;
      dedup.push(e);
    }
    const small = dedup.filter((e) => e.fs <= 15);
    await snap('v12-footer-ember.png');
    if (small.length) fail('EMBER_SMALL', { small });
    else ok({ smallCount: 0, remainingEmber: dedup });
  }
  await task.finish({ keep: [] });
}

// ======================= cross-viewport-geometry ==========================
if (MODE === 'cross-viewport-geometry') {
  const targets = [[1366, 660, false], [1120, 580, false], [390, 844, true]];
  const ids = ['clients', 'work', 'services', 'enquiry'];
  const all = {};
  const bad = [];
  for (const t of targets) {
    const vp = await setViewport(t[0], t[1], t[2]);
    if (vp.w !== t[0] || vp.h !== t[1]) { bad.push('viewport:' + JSON.stringify(t) + '!=' + JSON.stringify(vp)); break; }
    for (const id of ids) {
      await scrollToId(id);
      await page.waitForTimeout(1600);
      const r = await page.evaluate((sid) => {
        const sec = document.getElementById(sid);
        const sr = sec.getBoundingClientRect();
        const clipped = [...sec.querySelectorAll('*')]
          .filter((el) => el.children.length === 0 && el.textContent.trim())
          .filter((el) => {
            if (window.__isHidden(el)) return false;
            if (el.closest('.sr-only')) return false;
            const b = el.getBoundingClientRect();
            if (b.height === 0) return false;
            return b.bottom > sr.bottom + 2 || b.top < sr.top - 2;
          }).length;
        return {
          docOverflow: document.documentElement.scrollWidth > innerWidth + 1,
          offDoc: document.documentElement.scrollWidth - innerWidth,
          clipped,
        };
      }, id);
      all[t[0] + 'x' + t[1] + '/' + id] = r;
      if (r.docOverflow) bad.push(t[0] + 'x' + t[1] + '/' + id + ':docOverflow+' + r.offDoc);
      if (r.clipped !== 0) bad.push(t[0] + 'x' + t[1] + '/' + id + ':clipped=' + r.clipped);
    }
  }
  await snap('v12-cross-viewport.png');
  if (bad.length) fail('CROSS_VIEWPORT', { bad, all });
  else ok(all);
  await task.finish({ keep: [] });
}
`;
}

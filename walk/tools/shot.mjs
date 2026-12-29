// Drives the walk in headless Chrome. node tools/shot.mjs <script.json> [--size 1280x720] [--url http://localhost:5207] [--quality high]
// script: [{ "view": [set, x, y, heading, pitch, eye?], "out": "a.jpg" } | { "eval": "js" } | { "page": "ui.png" } | { "perf": 60 } | { "click": "#go" } | { "down"/"up"/"press": "KeyW" } | { "move": [dx, dy] } | { "wait": ms }]; "live": true anywhere lets time run
import puppeteer from 'puppeteer-core';
import { readFileSync, writeFileSync } from 'node:fs';

const a = process.argv.slice(2), opt = (k, d) => { const i = a.indexOf('--' + k); return i < 0 ? d : a[i + 1]; };
const [w, h] = opt('size', '1280x720').split('x').map(Number), steps = JSON.parse(readFileSync(a[0], 'utf8'));
const browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, protocolTimeout: 240000, defaultViewport: { width: w, height: h, deviceScaleFactor: 1 },
  args: ['--use-angle=d3d11', '--ignore-gpu-blocklist', '--enable-gpu', '--force_high_performance_gpu', '--hide-scrollbars', '--mute-audio', `--window-size=${w},${h}`] });
let code = 0;
try {
  const page = await browser.newPage(); page.on('console', (m) => { if (['error', 'warn'].includes(m.type()) && !m.text().includes('X3595')) console.log(`[${m.type()}]`, m.text().slice(0, 2500)); }); page.on('pageerror', (e) => { code = 1; console.log('[pageerror]', e.message); });
  const live = steps.some((s) => s.live); await page.goto(`${opt('url', 'http://localhost:5207')}/?quality=${opt('quality', 'high')}${live ? '' : '&freeze=1'}`, { waitUntil: 'load', timeout: 120000 }); await page.waitForFunction('window.__walk', { timeout: 60000 }); const t = Date.now(); await page.evaluate('window.__walk.ready'); console.log('ready', ((Date.now() - t) / 1000).toFixed(1), 's');
  for (const s of steps) {
    if (s.view) await page.evaluate((v) => window.__walk.view(...v), s.view);
    if (s.eval) { const r = await page.evaluate(s.eval); if (r !== undefined) console.log(JSON.stringify(r)); }
    if (s.click) await page.click(s.click);
    if (s.down) await page.keyboard.down(s.down);
    if (s.up) await page.keyboard.up(s.up);
    if (s.press) await page.keyboard.press(s.press);
    if (s.move) { await page.mouse.move(w / 2, h / 2); await page.mouse.down(); await page.mouse.move(w / 2 + s.move[0], h / 2 + s.move[1], { steps: 8 }); await page.mouse.up(); }
    if (s.wait) await new Promise((r) => setTimeout(r, s.wait));
    if (s.out) writeFileSync(s.out, Buffer.from((await page.evaluate('window.__walk.capture()')).split(',')[1], 'base64'));
    if (s.page) await page.screenshot({ path: s.page });
    if (s.perf) console.log('ms/frame', (await page.evaluate((n) => window.__walk.perf(n), s.perf)).toFixed(2), s.view?.[0] ?? '');
  }
  console.log(JSON.stringify(await page.evaluate('window.__walk.info()')));
} catch (e) { code = 1; console.log('[failed]', e.message); } finally { await browser.close(); }
process.exit(code);

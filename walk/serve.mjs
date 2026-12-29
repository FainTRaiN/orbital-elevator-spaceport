import { createServer } from 'node:http';
import { createReadStream, existsSync } from 'node:fs';
import { stat } from 'node:fs/promises';
import { spawn } from 'node:child_process';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), 'dist');
const TYPES = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json',
  '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.svg': 'image/svg+xml',
  '.gltf': 'model/gltf+json', '.glb': 'model/gltf-binary', '.bin': 'application/octet-stream', '.woff2': 'font/woff2',
};

const server = createServer(async (req, res) => {
  const rel = decodeURIComponent(new URL(req.url, 'http://localhost').pathname);
  const file = path.join(ROOT, rel === '/' ? 'index.html' : rel);
  if (!file.startsWith(ROOT + path.sep)) { res.writeHead(403).end(); return; }
  const info = await stat(file).catch(() => null);
  if (!info?.isFile()) { res.writeHead(404).end(); return; }
  res.writeHead(200, {
    'Content-Type': TYPES[path.extname(file).toLowerCase()] ?? 'application/octet-stream',
    'Content-Length': info.size,
    'Cache-Control': 'no-cache',
  });
  createReadStream(file).pipe(res);
});

// A fixed port keeps the browser's saved settings; a second copy falls back to any free port.
server.once('error', (e) => {
  if (e.code !== 'EADDRINUSE') throw e;
  server.listen(0, '127.0.0.1');
});
server.listen(Number(process.env.PORT) || 47820, '127.0.0.1');
server.on('listening', () => {
  const url = `http://127.0.0.1:${server.address().port}/`;
  console.log(`\n  제1우주공항 1인칭 탐사: ${url}\n  이 창을 닫으면 종료됩니다.\n`);
  if (!process.argv.includes('--no-open')) openViewer(url);
});

function openViewer(url) {
  // On dual-GPU laptops Chrome renders on the integrated GPU unless launched with this flag, and a
  // running Chrome ignores new flags, hence the separate profile.
  const roots = [process.env.ProgramFiles, process.env['ProgramFiles(x86)'], process.env.LOCALAPPDATA].filter(Boolean);
  const browser = ['Google/Chrome/Application/chrome.exe', 'Microsoft/Edge/Application/msedge.exe']
    .flatMap((rel) => roots.map((r) => path.join(r, rel)))
    .find((p) => existsSync(p));
  const [cmd, args] = browser
    ? [browser, [`--app=${url}`, '--force_high_performance_gpu', '--start-maximized', '--no-first-run', '--no-default-browser-check',
      `--user-data-dir=${path.join(os.tmpdir(), 'skyport-walk-browser')}`]]
    : ['cmd', ['/c', 'start', '', url]];
  spawn(cmd, args, { detached: true, stdio: 'ignore' }).unref();
}

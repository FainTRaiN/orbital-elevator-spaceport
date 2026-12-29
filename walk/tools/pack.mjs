// Puts an export of tools/blender into public/data. node tools/pack.mjs <folder with world.bin and world.json>
// world.bin is cut into gzipped slices because GitHub refuses files over 100 MiB.
import { readFileSync, writeFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import path from 'node:path';

const from = process.argv[2], to = path.join(import.meta.dirname, '../public/data'), STEP = 64 << 20;
const bin = readFileSync(path.join(from, 'world.bin')), js = JSON.parse(readFileSync(path.join(from, 'world.json'), 'utf8'));
js.bin = { size: bin.length, step: STEP, parts: [] };
for (let i = 0; i * STEP < bin.length; i++) {
  const name = `world-${i}.bin`, z = gzipSync(bin.subarray(i * STEP, (i + 1) * STEP), { level: 9 }); writeFileSync(path.join(to, name), z); js.bin.parts.push(name); console.log(name, (z.length / 1048576).toFixed(1), 'MiB');
}
writeFileSync(path.join(to, 'world.json'), JSON.stringify(js));

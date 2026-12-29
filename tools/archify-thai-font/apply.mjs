// ใส่ฟอนต์ไทย Mali ให้ archify: node apply.mjs [โฟลเดอร์ archify ...]
// รันซ้ำได้ และต้องรันใหม่ทุกครั้งที่อัปเดต archify
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const roots = process.argv.slice(2);
if (!roots.length) roots.push(path.join(os.homedir(), '.claude/skills/archify'));
const START = '/* archify-thai-font:start */', END = '/* archify-thai-font:end */';

// ใช้เฉพาะช่วงอักษรไทย ภาษาอื่นจึงยังใช้ฟอนต์เดิม
const faces = [['400', '400 500'], ['600', '600'], ['700', '700 800']].map(([file, weight]) => {
  const data = fs.readFileSync(path.join(here, `fonts/mali-thai-${file}.woff2`)).toString('base64');
  return `    @font-face { font-family: 'Mali'; font-style: normal; font-weight: ${weight}; font-display: swap; size-adjust: 92%;
      src: url(data:font/woff2;base64,${data}) format('woff2');
      unicode-range: U+0E01-0E5B; }`;
}).join('\n');
const license = fs.readFileSync(path.join(here, 'fonts/Mali-OFL.txt'), 'utf8').replace(/\r/g, '').trim();
const block = `${START}\n/*\nMali (Thai subset) by Cadson Demak, from Google Fonts.\n\n${license}\n*/\n${faces}\n${END}\n`;

const stack = (text) => text
  .replace(/'JetBrains Mono', (?!'Mali')/g, "'JetBrains Mono', 'Mali', ")
  .replace(/'Excalifont', (?!'Mali')/g, "'Excalifont', 'Mali', ")
  .replace(/font-family: -apple-system, /g, "font-family: 'Mali', -apple-system, ");

for (const root of roots) {
  const template = path.join(root, 'assets/template.html');
  let html = fs.readFileSync(template, 'utf8');
  const a = html.indexOf(START), b = html.indexOf(END);
  if (a >= 0 && b > a) html = html.slice(0, a) + html.slice(b + END.length).replace(/^\n/, '');
  const open = html.match(/<style id="archify-fonts">\r?\n?/);
  if (!open) throw new Error(`${template}: ไม่พบ <style id="archify-fonts">`);
  const at = open.index + open[0].length;
  fs.writeFileSync(template, stack(html.slice(0, at)) + block + stack(html.slice(at)));
  let changed = 1;
  for (const file of ['renderers/shared/svg-bake.mjs', 'renderers/class/render-class.mjs', 'story/story-svg.mjs', 'pr/story-svg.mjs']) {
    const target = path.join(root, file);
    if (!fs.existsSync(target)) continue;
    const before = fs.readFileSync(target, 'utf8'), after = stack(before);
    if (after !== before) { fs.writeFileSync(target, after); changed += 1; }
  }
  // ตัดบรรทัดไทยตามคำ ของเดิมตัดกลางคำ เช่น "โหลดข|องเดิม" (รุ่นเก่าไม่มีไฟล์นี้ จึงข้าม)
  const wrap = path.join(root, 'renderers/shared/wrapped-lines.mjs');
  if (fs.existsSync(wrap)) {
    const before = fs.readFileSync(wrap, 'utf8');
    const anchor = /(function tokens\(text, limit, measure, identifiers, words\) \{\r?\n)(?!  words \?\?= )/;
    const fix = "  words ??= /\\p{Script=Thai}/u.test(text) ? new Intl.Segmenter('th', { granularity: 'word' }) : undefined;\n";
    if (anchor.test(before)) { fs.writeFileSync(wrap, before.replace(anchor, (_, head) => head + fix)); changed += 1; }
    else if (!before.includes('Script=Thai')) console.warn(`เตือน: ${wrap} เปลี่ยนไป ยังไม่ได้แก้การตัดคำไทย`);
  }
  console.log(`ใส่ Mali แล้ว: ${root} (${changed} ไฟล์)`);
}

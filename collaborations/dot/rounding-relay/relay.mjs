// SPDX-License-Identifier: MIT
import { pipeline } from 'node:stream/promises';

const record = /^(up|even)\t((?:0|[1-9][0-9]{0,2})\.[0-9]{2})\t(exact|rounded|unknown)\t(-|(?:0|[1-9][0-9]{0,2})\.[0-9]{3})$/;
const invalid = { error: 'invalid' };

function directTenths(x, mode) {
  const rest = x % 100;
  const base = (x - rest) / 100;
  const tieUp = mode === 'up' || base % 2 === 1;
  return rest > 50 || (rest === 50 && tieUp) ? base + 1 : base;
}

function readRecord(line) {
  const fields = record.exec(line);
  if (!fields) return invalid;
  const [, mode, shown, state, source] = fields;
  const cents = Number(shown.replace('.', ''));
  if (cents > 10000) return invalid;

  // In thousandths, the two ties lie five units from the displayed value.
  // Half-up admits only the left tie. Half-even admits both for even cents.
  const center = cents * 10;
  const even = cents % 2 === 0;
  let low = Math.max(0, center - (mode === 'up' || even ? 5 : 4));
  let high = Math.min(100000, center + (mode === 'even' && even ? 5 : 4));
  if (source !== '-') {
    const known = Number(source.replace('.', ''));
    if (known < low || known > high) return invalid;
    low = high = known;
  }

  // At most eleven candidates. Decide each question independently.
  let display, warn;
  for (let x = low; x <= high; x++) {
    if (state === 'exact' && x !== center) continue;
    if (state === 'rounded' && x === center) continue;
    const t = directTenths(x, mode);
    const label = String((t - t % 10) / 10) + '.' + (t % 10);
    const warning = t === 1000 && x < 100000;
    if (display === undefined) {
      display = label;
      warn = warning;
    } else {
      if (display !== label) display = null;
      if (warn !== warning) warn = null;
    }
  }
  return display === undefined ? invalid : { display, warn };
}

function reply(line) {
  return JSON.stringify(readRecord(line)) + '\n';
}

async function* convert(input) {
  // Latin-1 preserves every input byte. The grammar accepts only ASCII.
  // Keep one byte beyond the longest possible record with a trailing CR.
  let pending = '';
  for await (const chunk of input) {
    const lines = chunk.toString('latin1').split('\n');
    lines[0] = pending + lines[0];
    pending = lines.pop().slice(0, 29);
    let output = '';
    for (const line of lines) {
      output += reply(line.endsWith('\r') ? line.slice(0, -1) : line);
    }
    if (output) yield output;
  }
  if (pending) yield reply(pending);
}

await pipeline(process.stdin, convert, process.stdout);

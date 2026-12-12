'use strict';

// Field sheets are uploaded as plain text, one "CODE COUNT" pair per line:
//
//   MALL 12
//   coot 3

function parseTallyLine(line) {
  const text = line.trim();
  if (text === '') return null;
  const parts = text.split(/\s+/);
  if (parts.length !== 2) throw new Error(`bad tally line: ${text}`);
  const [code, rawCount] = parts;
  if (!/^[A-Za-z]{4}$/.test(code)) throw new Error(`bad species code: ${code}`);
  if (!/^\d+$/.test(rawCount)) throw new Error(`bad count: ${rawCount}`);
  return { code: code.toUpperCase(), count: Number(rawCount) };
}

// Parses a whole sheet; a code that appears twice is added up.
function parseTallySheet(text) {
  const totals = new Map();
  text.split(/\r?\n/).forEach((line, index) => {
    let entry;
    try {
      entry = parseTallyLine(line);
    } catch (err) {
      throw new Error(`line ${index + 1}: ${err.message}`);
    }
    if (!entry) return;
    totals.set(entry.code, (totals.get(entry.code) || 0) + entry.count);
  });
  return [...totals].map(([code, count]) => ({ code, count }));
}

function formatTallyLine(entry) {
  return `${entry.code} ${entry.count}`;
}

module.exports = { parseTallyLine, parseTallySheet, formatTallyLine };

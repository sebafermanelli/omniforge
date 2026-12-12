'use strict';

const UNITS = ['B', 'KB', 'MB', 'GB'];

// 1536 -> '1.5 KB'. One decimal from KB up, none for plain bytes.
function formatBytes(bytes) {
  let value = bytes;
  let unit = 0;
  while (value >= 1024 && unit < UNITS.length - 1) {
    value /= 1024;
    unit += 1;
  }
  return unit === 0 ? `${value} B` : `${value.toFixed(1)} ${UNITS[unit]}`;
}

// Date -> 'YYYY-MM-DD' in UTC, the key used by download_counts.day.
function isoDay(date) {
  return date.toISOString().slice(0, 10);
}

module.exports = { formatBytes, isoDay };

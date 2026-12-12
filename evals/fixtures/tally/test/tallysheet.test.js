'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { parseTallyLine, parseTallySheet, formatTallyLine } = require('../src/tallysheet');

test('parseTallyLine reads a code and a count', () => {
  assert.deepEqual(parseTallyLine('MALL 12'), { code: 'MALL', count: 12 });
  assert.deepEqual(parseTallyLine('  coot   3 '), { code: 'COOT', count: 3 });
  assert.equal(parseTallyLine('   '), null);
});

test('parseTallyLine refuses malformed lines', () => {
  assert.throws(() => parseTallyLine('MALL'), /bad tally line/);
  assert.throws(() => parseTallyLine('MALL 1 2'), /bad tally line/);
  assert.throws(() => parseTallyLine('MALLARD 2'), /bad species code/);
  assert.throws(() => parseTallyLine('MALL two'), /bad count/);
});

test('parseTallySheet adds up repeated codes and reports the line', () => {
  assert.deepEqual(parseTallySheet('MALL 2\n\nCOOT 1\r\nmall 5\n'), [
    { code: 'MALL', count: 7 },
    { code: 'COOT', count: 1 },
  ]);
  assert.throws(() => parseTallySheet('MALL 2\nCOOT x'), /line 2: bad count: x/);
});

test('formatTallyLine is the inverse of parseTallyLine', () => {
  assert.equal(formatTallyLine({ code: 'GRHE', count: 4 }), 'GRHE 4');
  assert.deepEqual(parseTallyLine(formatTallyLine({ code: 'GRHE', count: 4 })), { code: 'GRHE', count: 4 });
});

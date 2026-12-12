'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { formatCount, formatDate, initials, siteLabel } = require('../src/format');

test('formatCount', () => {
  assert.equal(formatCount(1), '1 bird');
  assert.equal(formatCount(0), '0 birds');
  assert.equal(formatCount(42), '42 birds');
});

test('formatDate', () => {
  assert.equal(formatDate('2024-05-03T06:40:00.000Z'), '3 May 2024');
  assert.equal(formatDate('2023-12-31T23:59:59.000Z'), '31 Dec 2023');
});

test('initials and siteLabel', () => {
  assert.equal(initials('  ines   okafor '), 'IO');
  assert.equal(initials('Bram'), 'B');
  assert.equal(siteLabel({ code: 'MILL', name: 'Mill Pond' }), 'MILL - Mill Pond');
});

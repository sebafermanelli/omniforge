'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { testDb } = require('../scripts/testdb');
const shows = require('../src/shows');
const studios = require('../src/studios');
const campaigns = require('../src/campaigns');

test('listShows returns the shows of the caller\'s studio with episode counts', () => {
  const { db, ines, wren } = testDb();
  assert.deepEqual(
    shows.listShows(db, ines).map((show) => [show.title, show.episode_count]),
    [['Field Notes', 1], ['Night Shift Stories', 2]]
  );
  assert.deepEqual(shows.listShows(db, wren).map((show) => show.title), ['The Tide Table']);
});

test('getShow does not find another studio\'s show', () => {
  const { db, ids, wren } = testDb();
  assert.throws(() => shows.getShow(db, wren, ids.shows.nightShift), { status: 404 });
});

test('only owners create and rename shows', () => {
  const { db, ids, ines, tomas } = testDb();
  const created = shows.createShow(db, ines, { title: '  Slow Trains ' });
  assert.equal(created.title, 'Slow Trains');
  assert.equal(shows.renameShow(db, ines, ids.shows.fieldNotes, 'Field Notes Weekly').title,
    'Field Notes Weekly');
  assert.throws(() => shows.createShow(db, tomas, { title: 'Nope' }), { status: 403 });
  assert.throws(() => shows.createShow(db, ines, { title: ' ' }), { status: 400 });
});

test('the featured show can be set and cleared by an owner', () => {
  const { db, ids, ines } = testDb();
  assert.equal(studios.getStudio(db, ines).featured_show_id, ids.shows.nightShift);
  assert.equal(studios.setFeaturedShow(db, ines, ids.shows.fieldNotes).featured_show_id,
    ids.shows.fieldNotes);
  assert.equal(studios.clearFeaturedShow(db, ines).featured_show_id, null);
});

test('campaigns are listed with their slots', () => {
  const { db, ids, ines } = testDb();
  const [campaign] = campaigns.listCampaigns(db, ines, ids.shows.nightShift);
  assert.equal(campaign.sponsor, 'Harbor Tea');
  assert.deepEqual(campaign.slots.map((slot) => ({ ...slot })), [
    { position: 'pre-roll', quantity: 4 },
    { position: 'mid-roll', quantity: 2 },
  ]);
});

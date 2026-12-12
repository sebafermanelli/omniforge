'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { freshDb } = require('./helpers');
const { startSurvey, closeSurvey, countSurveysForSite, latestSurveyForSite } = require('../src/surveys');
const { recordSighting, sightingsForSurvey, tallyForSurvey } = require('../src/sightings');
const { findSpeciesByCode, listSpecies } = require('../src/species');
const { importObservers, findObserverByEmail } = require('../src/observers');
const { percent, surveyTotals, closedRate } = require('../src/stats');
const { route } = require('../src/server');

test('surveys are counted per site and the latest one is found', () => {
  const db = freshDb();
  assert.equal(countSurveysForSite(db, 1), 0);
  assert.equal(latestSurveyForSite(db, 1), null);
  startSurvey(db, { siteId: 1, startedAt: '2024-04-01T06:00:00.000Z' });
  const second = startSurvey(db, { siteId: 1, startedAt: '2024-04-08T06:00:00.000Z' });
  assert.equal(countSurveysForSite(db, 1), 2);
  assert.equal(latestSurveyForSite(db, 1).id, second.id);
  assert.throws(() => startSurvey(db, { siteId: 99 }), /unknown site/);
});

test('sightings add up into a tally and stop when the survey is closed', () => {
  const db = freshDb();
  const survey = startSurvey(db, { siteId: 1 });
  const mallard = findSpeciesByCode(db, 'MALL');
  const coot = findSpeciesByCode(db, 'COOT');
  recordSighting(db, { surveyId: survey.id, speciesId: mallard.id, count: 4 });
  recordSighting(db, { surveyId: survey.id, speciesId: coot.id, count: 9 });
  recordSighting(db, { surveyId: survey.id, speciesId: mallard.id, count: 2, ringCode: 'NL100204' });
  assert.equal(sightingsForSurvey(db, survey.id).length, 3);
  assert.deepEqual(tallyForSurvey(db, survey.id).map((row) => [row.code, row.count]), [['COOT', 9], ['MALL', 6]]);
  assert.deepEqual(surveyTotals(db, survey.id), { species: 2, birds: 15 });
  assert.throws(() => recordSighting(db, { surveyId: survey.id, speciesId: coot.id, count: 0 }), /positive integer/);
  closeSurvey(db, survey.id);
  assert.throws(() => recordSighting(db, { surveyId: survey.id, speciesId: coot.id, count: 1 }), /closed/);
  assert.throws(() => closeSurvey(db, survey.id), /already closed/);
  assert.equal(closedRate(db, 1), 100);
});

test('percent rounds to a whole number', () => {
  assert.equal(percent(1, 3), 33);
  assert.equal(percent(2, 3), 67);
  assert.equal(percent(0, 0), 0);
});

test('observers are imported and found by email', () => {
  const db = freshDb();
  const added = importObservers(db, [
    { email: 'greta.holm@example.org', name: 'Greta Holm' },
    { email: '', name: 'No Email' },
  ]);
  assert.equal(added, 1);
  assert.equal(findObserverByEmail(db, 'greta.holm@example.org').name, 'Greta Holm');
  assert.equal(findObserverByEmail(db, 'nobody@example.org'), null);
});

test('the API routes answer with JSON bodies', () => {
  const db = freshDb();
  startSurvey(db, { siteId: 2 });
  assert.equal(route(db, 'GET', '/api/species')[1].length, listSpecies(db).length);
  assert.deepEqual(route(db, 'GET', '/api/chapters/1/sites')[1].map((s) => s.code), ['MILL', 'WEIR']);
  assert.equal(route(db, 'GET', '/api/sites/2')[1].surveyCount, 1);
  assert.equal(route(db, 'GET', '/api/surveys/1')[1].totals.birds, 0);
  assert.equal(route(db, 'GET', '/api/sites/77')[0], 404);
  assert.equal(route(db, 'POST', '/api/species')[0], 405);
});

'use strict';

const { now } = require('./db');

function startSurvey(db, { siteId, observerId = null, startedAt = now() }) {
  const site = db.prepare('SELECT id FROM sites WHERE id = ?').get(siteId);
  if (!site) throw new Error('unknown site');
  const result = db
    .prepare('INSERT INTO surveys (site_id, observer_id, started_at, status) VALUES (?, ?, ?, ?)')
    .run(siteId, observerId, startedAt, 'open');
  return getSurvey(db, Number(result.lastInsertRowid));
}

function closeSurvey(db, id) {
  const survey = getSurvey(db, id);
  if (!survey) throw new Error('unknown survey');
  if (survey.status === 'closed') throw new Error('survey already closed');
  db.prepare('UPDATE surveys SET status = ? WHERE id = ?').run('closed', id);
  return getSurvey(db, id);
}

function getSurvey(db, id) {
  return db.prepare('SELECT * FROM surveys WHERE id = ?').get(id) || null;
}

function countSurveysForSite(db, siteId) {
  return db.prepare('SELECT COUNT(*) AS n FROM surveys WHERE site_id = ?').get(siteId).n;
}

// The most recent survey at a site, or null when it was never surveyed.
function latestSurveyForSite(db, siteId) {
  const row = db
    .prepare('SELECT * FROM surveys WHERE site_id = ? ORDER BY started_at DESC LIMIT 1')
    .get(siteId);
  return row || null;
}

module.exports = { startSurvey, closeSurvey, getSurvey, countSurveysForSite, latestSurveyForSite };

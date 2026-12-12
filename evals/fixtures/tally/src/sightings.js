'use strict';

const { now } = require('./db');
const { getSurvey } = require('./surveys');

function recordSighting(db, { surveyId, speciesId, count, ringCode = null, notedAt = now() }) {
  const survey = getSurvey(db, surveyId);
  if (!survey) throw new Error('unknown survey');
  if (survey.status !== 'open') throw new Error('survey is closed');
  if (!Number.isInteger(count) || count < 1) throw new Error('count must be a positive integer');
  const result = db
    .prepare(
      'INSERT INTO sightings (survey_id, species_id, count, noted_at, ring_code) VALUES (?, ?, ?, ?, ?)'
    )
    .run(surveyId, speciesId, count, notedAt, ringCode);
  return db.prepare('SELECT * FROM sightings WHERE id = ?').get(Number(result.lastInsertRowid));
}

function sightingsForSurvey(db, surveyId) {
  return db.prepare('SELECT * FROM sightings WHERE survey_id = ? ORDER BY noted_at, id').all(surveyId);
}

// Birds per species for one survey, biggest count first.
function tallyForSurvey(db, surveyId) {
  return db
    .prepare(
      `SELECT sp.code, sp.common_name, SUM(s.count) AS count
         FROM sightings s JOIN species sp ON sp.id = s.species_id
        WHERE s.survey_id = ?
        GROUP BY sp.id
        ORDER BY count DESC, sp.code`
    )
    .all(surveyId);
}

module.exports = { recordSighting, sightingsForSurvey, tallyForSurvey };

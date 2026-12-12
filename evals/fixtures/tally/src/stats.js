'use strict';

// Whole-number percentage of part in total (0 when there is no total).
function percent(part, total) {
  if (!total) return 0;
  return Math.round((part / total) * 100);
}

function surveyTotals(db, surveyId) {
  const row = db
    .prepare(
      'SELECT COUNT(DISTINCT species_id) AS species, COALESCE(SUM(count), 0) AS birds FROM sightings WHERE survey_id = ?'
    )
    .get(surveyId);
  return { species: row.species, birds: row.birds };
}

// Share of a site's surveys that were closed (handed in), as a percentage.
function closedRate(db, siteId) {
  const row = db
    .prepare(
      "SELECT COUNT(*) AS total, COALESCE(SUM(status = 'closed'), 0) AS closed FROM surveys WHERE site_id = ?"
    )
    .get(siteId);
  return percent(row.closed, row.total);
}

module.exports = { percent, surveyTotals, closedRate };

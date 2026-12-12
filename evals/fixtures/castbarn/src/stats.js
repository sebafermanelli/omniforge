'use strict';

// One row per episode and day. The CDN reports the running total for the day,
// so a later report for the same day replaces the earlier one.
function recordDownloads(db, episodeId, day, downloads) {
  db.prepare(
    `INSERT INTO download_counts (episode_id, day, downloads) VALUES (?, ?, ?)
     ON CONFLICT (episode_id, day) DO UPDATE SET downloads = excluded.downloads`
  ).run(episodeId, day, downloads);
}

function episodeDownloads(db, episodeId) {
  const row = db.prepare(
    'SELECT COALESCE(SUM(downloads), 0) AS total FROM download_counts WHERE episode_id = ?'
  ).get(episodeId);
  return row.total;
}

module.exports = { recordDownloads, episodeDownloads };

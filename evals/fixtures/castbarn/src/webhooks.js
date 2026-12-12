'use strict';

const { badRequest, notFound } = require('./errors');
const { recordDownloads } = require('./stats');

// The transcription service finished an episode: mark it and charge the
// minutes it used to the studio's balance.
function onTranscriptCompleted(db, event) {
  const episode = db.prepare(
    `SELECT e.id, s.studio_id FROM episodes e JOIN shows s ON s.id = e.show_id WHERE e.id = ?`
  ).get(event.episodeId);
  if (!episode) throw notFound('episode');
  db.prepare("UPDATE episodes SET transcript_status = 'ready' WHERE id = ?").run(episode.id);
  db.prepare('UPDATE studios SET transcript_minutes = transcript_minutes - ? WHERE id = ?')
    .run(event.minutes, episode.studio_id);
}

// The CDN's daily report for one episode.
function onDownloadsReported(db, event) {
  recordDownloads(db, event.episodeId, event.day, event.downloads);
}

const HANDLERS = {
  'transcript.completed': onTranscriptCompleted,
  'downloads.reported': onDownloadsReported,
};

// Entry point for POST /webhooks. `event` is the parsed JSON body; every
// event has a string `id` and a `type`. Types we do not know are acknowledged
// and dropped. Throwing makes the server answer with an error status.
function handleWebhook(db, event) {
  if (!event || typeof event.id !== 'string' || typeof event.type !== 'string') {
    throw badRequest('malformed event');
  }
  const handler = HANDLERS[event.type];
  if (!handler) return { ok: true, ignored: true };
  handler(db, event);
  return { ok: true };
}

module.exports = { handleWebhook };

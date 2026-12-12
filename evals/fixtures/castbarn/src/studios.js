'use strict';

const { requireSession, requireOwner } = require('./sessions');
const { getShow } = require('./shows');

function getStudio(db, session) {
  requireSession(session);
  return db.prepare(
    'SELECT id, name, transcript_minutes, featured_show_id FROM studios WHERE id = ?'
  ).get(session.studioId);
}

// The featured show is the one the studio's public page opens with.
function setFeaturedShow(db, session, showId) {
  requireOwner(session);
  const show = getShow(db, session, showId);
  db.prepare('UPDATE studios SET featured_show_id = ? WHERE id = ?').run(show.id, session.studioId);
  return getStudio(db, session);
}

function clearFeaturedShow(db, session) {
  requireOwner(session);
  db.prepare('UPDATE studios SET featured_show_id = NULL WHERE id = ?').run(session.studioId);
  return getStudio(db, session);
}

module.exports = { getStudio, setFeaturedShow, clearFeaturedShow };

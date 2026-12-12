'use strict';

const fs = require('node:fs');
const path = require('node:path');
const { badRequest } = require('./errors');
const { formatBytes } = require('./format');
const { getShow } = require('./shows');

const MAX_COVER_BYTES = 2 * 1024 * 1024;

// Read on every call so tests and scripts can point it somewhere else.
function mediaRoot() {
  return process.env.CASTBARN_MEDIA || path.join(__dirname, '..', 'media');
}

// The name a file is stored under: the upload's own file name without any
// folder part, lower-cased, with everything outside [a-z0-9._-] turned into '-'.
function safeName(filename) {
  const base = path.basename(String(filename).replace(/\\/g, '/'));
  const cleaned = base.toLowerCase().replace(/[^a-z0-9._-]+/g, '-').replace(/^[-.]+/, '');
  if (!cleaned) throw badRequest('file name is not usable');
  return cleaned;
}

// upload is { filename, data } with data a Buffer. Paths saved in the
// database are always relative to the media folder, with forward slashes.
function saveCover(db, session, showId, upload) {
  const show = getShow(db, session, showId);
  if (!Buffer.isBuffer(upload.data) || upload.data.length === 0) throw badRequest('empty upload');
  if (upload.data.length > MAX_COVER_BYTES) {
    throw badRequest(`cover is larger than ${formatBytes(MAX_COVER_BYTES)}`);
  }
  const relPath = `covers/${safeName(upload.filename)}`;
  const target = path.join(mediaRoot(), relPath);
  fs.mkdirSync(path.dirname(target), { recursive: true });
  fs.writeFileSync(target, upload.data);
  db.prepare('UPDATE shows SET cover_path = ? WHERE id = ?').run(relPath, show.id);
  return relPath;
}

function readMedia(relPath) {
  return fs.readFileSync(path.join(mediaRoot(), relPath));
}

module.exports = { mediaRoot, safeName, saveCover, readMedia, MAX_COVER_BYTES };

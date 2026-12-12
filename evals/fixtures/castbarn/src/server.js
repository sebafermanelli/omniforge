'use strict';

const http = require('node:http');
const { openDb } = require('./db');
const { AppError, badRequest, unauthorized } = require('./errors');
const sessions = require('./sessions');
const studios = require('./studios');
const shows = require('./shows');
const episodes = require('./episodes');
const stats = require('./stats');
const campaigns = require('./campaigns');
const media = require('./media');
const { handleWebhook } = require('./webhooks');

// [method, path, handler(db, session, req), public?]. `req.id` is the number
// in the path, `req.body` the parsed JSON body ({} when there is none).
const ROUTES = [
  ['POST', '/login', (db, s, req) => ({ token: sessions.login(db, req.body.email, req.body.password) }), true],
  ['POST', '/webhooks', (db, s, req) => handleWebhook(db, req.body), true],
  ['GET', '/studio', (db, s) => studios.getStudio(db, s)],
  ['PUT', '/studio/featured/:id', (db, s, req) => studios.setFeaturedShow(db, s, req.id)],
  ['DELETE', '/studio/featured', (db, s) => studios.clearFeaturedShow(db, s)],
  ['GET', '/shows', (db, s) => shows.listShows(db, s)],
  ['POST', '/shows', (db, s, req) => shows.createShow(db, s, req.body)],
  ['GET', '/shows/:id', (db, s, req) => shows.getShow(db, s, req.id)],
  ['PUT', '/shows/:id', (db, s, req) => shows.renameShow(db, s, req.id, req.body.title)],
  ['POST', '/shows/:id/cover', (db, s, req) => media.saveCover(db, s, req.id, {
    filename: req.body.filename, data: Buffer.from(String(req.body.data || ''), 'base64'),
  })],
  ['GET', '/shows/:id/episodes', (db, s, req) => episodes.listEpisodes(db, s, req.id)],
  ['POST', '/shows/:id/episodes', (db, s, req) => episodes.createEpisode(db, s, req.id, req.body)],
  ['GET', '/episodes/:id/downloads', (db, s, req) => ({ total: stats.episodeDownloads(db, req.id) })],
  ['GET', '/shows/:id/campaigns', (db, s, req) => campaigns.listCampaigns(db, s, req.id)],
  ['GET', '/episodes/:id', (db, s, req) => episodes.getEpisode(db, s, req.id)],
  ['DELETE', '/episodes/:id', (db, s, req) => episodes.deleteEpisode(db, s, req.id)],
  ['POST', '/episodes/:id/publish', (db, s, req) => episodes.publishEpisode(db, s, req.id)],
  ['GET', '/episodes/:id/chapters', (db, s, req) => episodes.listChapters(db, s, req.id)],
  ['POST', '/episodes/:id/chapters', (db, s, req) => episodes.addChapter(db, s, req.id, req.body)],
];

function findRoute(method, pathname) {
  for (const [routeMethod, pattern, handler, isPublic] of ROUTES) {
    if (routeMethod !== method) continue;
    const regex = new RegExp(`^${pattern.replace(':id', '(\\d+)')}$`);
    const match = regex.exec(pathname);
    if (match) return { handler, isPublic: Boolean(isPublic), id: match[1] ? Number(match[1]) : null };
  }
  return null;
}

async function readBody(req) {
  const chunks = [];
  for await (const chunk of req) chunks.push(chunk);
  if (chunks.length === 0) return {};
  try {
    return JSON.parse(Buffer.concat(chunks).toString('utf8'));
  } catch {
    throw badRequest('body is not valid JSON');
  }
}

// Answers one request: { status, body }. Kept apart from http so tests can call it.
function dispatch(db, { method, pathname, token, body }) {
  try {
    const route = findRoute(method, pathname);
    if (!route) return { status: 404, body: { error: 'no such route' } };
    const session = sessions.resolveSession(db, token);
    if (!route.isPublic && !session) throw unauthorized();
    const result = route.handler(db, session, { id: route.id, body: body || {} });
    return { status: 200, body: result === undefined ? { ok: true } : result };
  } catch (err) {
    if (err instanceof AppError) return { status: err.status, body: { error: err.message } };
    console.error(err);
    return { status: 500, body: { error: 'internal error' } };
  }
}

function createServer(db) {
  return http.createServer(async (req, res) => {
    let answer;
    try {
      const body = await readBody(req);
      const token = (req.headers.authorization || '').replace(/^Bearer\s+/i, '') || null;
      const { pathname } = new URL(req.url, 'http://localhost');
      answer = dispatch(db, { method: req.method, pathname, token, body });
    } catch (err) {
      answer = { status: err.status || 500, body: { error: err.message } };
    }
    res.writeHead(answer.status, { 'content-type': 'application/json' });
    res.end(JSON.stringify(answer.body));
  });
}

if (require.main === module) {
  const port = Number(process.env.PORT || 4310);
  createServer(openDb()).listen(port, () => console.log(`castbarn listening on :${port}`));
}

module.exports = { createServer, dispatch, ROUTES };

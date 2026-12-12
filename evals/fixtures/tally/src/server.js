'use strict';

const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const { openDatabase } = require('./db');
const { getSite, listSites } = require('./sites');
const { listSpecies } = require('./species');
const { getSurvey, countSurveysForSite } = require('./surveys');
const { tallyForSurvey } = require('./sightings');
const { surveyTotals } = require('./stats');

// Returns [status, body] for an API request. Kept apart from the socket so
// tests can call it directly.
function route(db, method, pathname) {
  if (method !== 'GET') return [405, { error: 'method not allowed' }];
  const parts = pathname.split('/').filter(Boolean);
  if (parts[0] !== 'api') return [404, { error: 'not found' }];

  if (parts[1] === 'species' && parts.length === 2) return [200, listSpecies(db)];
  if (parts[1] === 'chapters' && parts[3] === 'sites' && parts.length === 4) {
    return [200, listSites(db, Number(parts[2]))];
  }
  if (parts[1] === 'sites' && parts.length === 3) {
    const site = getSite(db, Number(parts[2]));
    if (!site) return [404, { error: 'unknown site' }];
    return [200, { ...site, surveyCount: countSurveysForSite(db, site.id) }];
  }
  if (parts[1] === 'surveys' && parts.length === 3) {
    const survey = getSurvey(db, Number(parts[2]));
    if (!survey) return [404, { error: 'unknown survey' }];
    return [200, { ...survey, totals: surveyTotals(db, survey.id), tally: tallyForSurvey(db, survey.id) }];
  }
  return [404, { error: 'not found' }];
}

function createServer(db) {
  return http.createServer((req, res) => {
    const { pathname } = new URL(req.url, 'http://localhost');
    if (pathname === '/' || pathname === '/tally.html') {
      res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' });
      res.end(fs.readFileSync(path.join(__dirname, '..', 'public', 'tally.html')));
      return;
    }
    const [status, body] = route(db, req.method, pathname);
    res.writeHead(status, { 'content-type': 'application/json' });
    res.end(JSON.stringify(body));
  });
}

if (require.main === module) {
  const port = Number(process.env.PORT) || 8043;
  createServer(openDatabase()).listen(port, () => console.log(`tally listening on :${port}`));
}

module.exports = { route, createServer };

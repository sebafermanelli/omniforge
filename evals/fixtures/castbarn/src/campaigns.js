'use strict';

const { getShow } = require('./shows');

// A campaign is one sponsor's booking on a show. Each slot says where the
// sponsor read goes (pre-roll, mid-roll, post-roll) and in how many episodes.
function listCampaigns(db, session, showId) {
  const show = getShow(db, session, showId);
  const campaigns = db.prepare(
    'SELECT id, sponsor, created_at FROM campaigns WHERE show_id = ? ORDER BY id'
  ).all(show.id);
  const slots = db.prepare(
    'SELECT position, quantity FROM campaign_slots WHERE campaign_id = ? ORDER BY id'
  );
  return campaigns.map((campaign) => ({ ...campaign, slots: slots.all(campaign.id) }));
}

module.exports = { listCampaigns };

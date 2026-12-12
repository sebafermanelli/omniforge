'use strict';

function formatCount(n) {
  return n === 1 ? '1 bird' : `${n} birds`;
}

// '2024-05-03T06:40:00.000Z' -> '3 May 2024'
function formatDate(iso) {
  const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const [year, month, day] = iso.slice(0, 10).split('-').map(Number);
  return `${day} ${months[month - 1]} ${year}`;
}

function initials(name) {
  return name
    .trim()
    .split(/\s+/)
    .filter(Boolean)
    .map((word) => word[0].toUpperCase())
    .join('');
}

function siteLabel(site) {
  return `${site.code} - ${site.name}`;
}

module.exports = { formatCount, formatDate, initials, siteLabel };

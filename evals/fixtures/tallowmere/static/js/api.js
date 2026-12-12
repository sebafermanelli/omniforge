/* Shared helpers: API calls and small DOM utilities. Loaded first on every page. */
var Api = {
  get: function (path) {
    return fetch('/api' + path).then(function (res) { return res.json(); });
  },
  send: function (method, path, body) {
    return fetch('/api' + path, {
      method: method,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body)
    }).then(function (res) { return res.json(); });
  }
};

var DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
var MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

function el(tag, className, text) {
  var node = document.createElement(tag);
  if (className) { node.className = className; }
  if (text !== undefined && text !== null) { node.textContent = text; }
  return node;
}

function formatDate(iso) {
  var parts = iso.split('-');
  var day = new Date(Number(parts[0]), Number(parts[1]) - 1, Number(parts[2]));
  return DAYS[day.getDay()] + ' ' + day.getDate() + ' ' + MONTHS[day.getMonth()];
}

function queryParam(name) {
  return new URLSearchParams(window.location.search).get(name);
}

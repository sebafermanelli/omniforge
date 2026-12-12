/* pieces.html: the repertoire, with a filter box. */
(function () {
  var list = document.getElementById('piece-list');
  var filter = document.getElementById('piece-filter');
  var pieces = [];

  function render() {
    var needle = filter.value.trim().toLowerCase();
    list.innerHTML = '';
    pieces.forEach(function (piece) {
      if (piece.title.toLowerCase().indexOf(needle) === -1) { return; }
      var item = el('li');
      item.appendChild(el('span', 'piece-title', piece.title));
      item.appendChild(el('span', 'badge badge-' + piece.status, piece.status));
      list.appendChild(item);
    });
  }

  filter.addEventListener('input', render);
  Api.get('/pieces').then(function (rows) {
    pieces = rows;
    render();
  });
})();

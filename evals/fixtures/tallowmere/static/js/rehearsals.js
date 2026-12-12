/* index.html: the list of upcoming rehearsals. */
(function () {
  var list = document.getElementById('rehearsal-list');

  Api.get('/rehearsals').then(function (rows) {
    document.getElementById('empty-note').hidden = rows.length > 0;
    rows.forEach(function (row) {
      var item = el('li');
      var link = el('a', 'rehearsal-row');
      link.href = 'rehearsal.html?id=' + row.id;
      link.appendChild(el('span', 'when', formatDate(row.date) + ', ' + row.start));
      link.appendChild(el('span', 'where', row.venue_name));
      link.appendChild(el('span', 'count', row.piece_count + ' pieces · ' + row.confirmed + ' coming'));
      item.appendChild(link);
      list.appendChild(item);
    });
  });
})();

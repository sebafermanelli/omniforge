/* rehearsal.html?id=N: the plan and the attendance sheet of one rehearsal. */
(function () {
  var id = queryParam('id');
  var plan = document.getElementById('plan-list');
  var attendance = document.getElementById('attendance-list');

  function render(data) {
    document.title = formatDate(data.date) + ' – Tallowmere Voices';
    document.getElementById('rehearsal-title').textContent = formatDate(data.date) + ', ' + data.start;
    document.getElementById('rehearsal-where').textContent = data.venue.name + ', ' + data.venue.address;
    document.getElementById('confirmed-count').textContent = data.confirmed + ' yes';

    plan.innerHTML = '';
    data.pieces.forEach(function (piece) {
      var item = el('li');
      item.appendChild(el('span', 'piece-title', piece.title));
      item.appendChild(el('span', 'badge badge-' + piece.status, piece.status));
      plan.appendChild(item);
    });

    attendance.innerHTML = '';
    data.attendance.forEach(function (row) {
      var item = el('li');
      item.appendChild(el('span', 'singer-name', row.name));
      item.appendChild(el('span', 'singer-part', row.voice_part || '—'));
      ['yes', 'no'].forEach(function (answer) {
        var button = el('button', 'btn btn-small', answer === 'yes' ? 'Yes' : 'No');
        button.type = 'button';
        if (row.answer === answer) { button.className += ' is-on'; }
        button.addEventListener('click', function () {
          Api.send('POST', '/rehearsals/' + id + '/rsvp', { singer_id: row.singer_id, answer: answer })
            .then(render);
        });
        item.appendChild(button);
      });
      attendance.appendChild(item);
    });
  }

  Api.get('/rehearsals/' + id).then(render);
})();

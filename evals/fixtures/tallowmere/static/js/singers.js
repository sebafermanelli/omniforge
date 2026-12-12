/* singers.html: the roster and the "add singer" form. */
(function () {
  var body = document.getElementById('roster-body');
  var form = document.getElementById('singer-form');
  var flash = document.getElementById('flash');

  function load() {
    Api.get('/singers').then(function (rows) {
      body.innerHTML = '';
      rows.forEach(function (row) {
        var tr = el('tr');
        tr.appendChild(el('td', '', row.name));
        tr.appendChild(el('td', 'part', row.voice_part || '—'));
        tr.appendChild(el('td', '', row.email));
        body.appendChild(tr);
      });
    });
  }

  form.addEventListener('submit', function (event) {
    event.preventDefault();
    var payload = {
      name: form.elements.name.value,
      email: form.elements.email.value
    };
    Api.send('POST', '/singers', payload).then(function () {
      form.reset();
      flash.textContent = 'Singer added';
      load();
    });
  });

  load();
})();

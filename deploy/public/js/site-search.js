/* In-browser search for the static site. Reads /public/js/search-index.json. */
(function () {
  'use strict';

  var box = document.getElementById('search-results');
  if (!box) return;

  var lang = box.getAttribute('data-lang') || 'en';
  var T = lang === 'fr'
    ? { results: 'Résultats pour', none: 'Aucun résultat pour', empty: 'Entrez un mot à rechercher.', error: 'La recherche est indisponible pour le moment.', one: 'résultat', many: 'résultats' }
    : { results: 'Results for', none: 'No results for', empty: 'Enter a word to search for.', error: 'Search is not available right now.', one: 'result', many: 'results' };

  function param(name) {
    var m = new RegExp('[?&]' + name + '=([^&]*)').exec(window.location.search);
    return m ? decodeURIComponent(m[1].replace(/\+/g, ' ')).trim() : '';
  }

  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function escRe(s) { return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }

  function fold(s) {
    s = String(s).toLowerCase();
    return s.normalize ? s.normalize('NFD').replace(/[\u0300-\u036f]/g, '') : s;
  }

  function highlight(text, words) {
    var out = esc(text);
    words.forEach(function (w) {
      out = out.replace(new RegExp('(' + escRe(esc(w)) + ')', 'ig'), '<mark>$1</mark>');
    });
    return out;
  }

  function snippet(text, words) {
    var low = fold(text), first = -1;
    words.forEach(function (w) {
      var i = low.indexOf(fold(w));
      if (i >= 0 && (first < 0 || i < first)) first = i;
    });
    var start = Math.max(0, first < 0 ? 0 : first - 70);
    var piece = text.substr(start, 220);
    return (start > 0 ? '… ' : '') + piece + (start + 220 < text.length ? ' …' : '');
  }

  function render(q, pages) {
    var words = q.split(/\s+/).filter(function (w) { return w.length > 1; });
    var foldedWords = words.map(fold);
    var hits = [];

    pages.forEach(function (p) {
      if (p.lang !== lang) return;
      var title = fold(p.title), text = fold(p.text), score = 0, all = true;
      foldedWords.forEach(function (w) {
        var inTitle = title.indexOf(w) >= 0;
        var count = text.split(w).length - 1;
        if (!inTitle && count === 0) { all = false; return; }
        score += (inTitle ? 10 : 0) + Math.min(count, 10);
      });
      if (all && words.length) hits.push({ page: p, score: score });
    });

    hits.sort(function (a, b) { return b.score - a.score; });

    var html = '<p class="search-count">' + (hits.length ? T.results : T.none) + ' <strong>' + esc(q) + '</strong>' +
      (hits.length ? ' (' + hits.length + ' ' + (hits.length === 1 ? T.one : T.many) + ')' : '') + '</p>';

    if (hits.length) {
      html += '<ul class="search-list">';
      hits.forEach(function (h) {
        html += '<li class="search-item"><a href="' + esc(h.page.url) + '">' + highlight(h.page.title, words) + '</a>' +
          '<p>' + highlight(snippet(h.page.text, words), words) + '</p></li>';
      });
      html += '</ul>';
    }
    box.innerHTML = html;
  }

  var q = param('q');
  var input = document.getElementById('searchInput');
  if (input && q) input.value = q;

  if (!q) { box.innerHTML = '<p>' + T.empty + '</p>'; return; }

  var xhr = new XMLHttpRequest();
  xhr.open('GET', '/public/js/search-index.json', true);
  xhr.onload = function () {
    if (xhr.status !== 200) { box.innerHTML = '<p>' + T.error + '</p>'; return; }
    try { render(q, JSON.parse(xhr.responseText)); }
    catch (e) { box.innerHTML = '<p>' + T.error + '</p>'; }
  };
  xhr.onerror = function () { box.innerHTML = '<p>' + T.error + '</p>'; };
  xhr.send();
})();

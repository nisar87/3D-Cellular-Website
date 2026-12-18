/* Marks the menu item for the page the visitor is on (the original markup always marks Home). */
(function () {
  try {
    var here = decodeURIComponent(location.pathname).replace(/\/+$/, '') || '/home';
    if (here === '/index' || here === '') here = '/home';
    var items = document.querySelectorAll('.navbar-nav > li.nav-item');
    var match = null;
    for (var i = 0; i < items.length; i++) {
      var links = items[i].querySelectorAll('a');
      for (var j = 0; j < links.length; j++) {
        var href = decodeURIComponent(links[j].getAttribute('href') || '').replace(/\/+$/, '');
        if (href === here || (here === '/home' && href === '/accueil' && false)) { match = items[i]; break; }
      }
      if (match) break;
    }
    for (var k = 0; k < items.length; k++) items[k].classList.remove('active');
    if (match) match.classList.add('active');
  } catch (e) { /* menu stays as it was */ }
})();

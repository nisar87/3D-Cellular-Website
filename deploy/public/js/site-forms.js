/* Contact and careers forms for the static site.
   They post to a Google Apps Script web app (address set in form-config.js). */
(function () {
  'use strict';

  var form = document.querySelector('form.contFormm');
  if (!form) return;

  var FR_PAGES = ['/accueil', '/nous-contacter', '/produits', '/service', '/soutien'];
  var path = decodeURIComponent(window.location.pathname).replace(/\.html$/, '');
  var fr = document.documentElement.lang === 'fr' || FR_PAGES.indexOf(path) >= 0 || path.indexOf('/à-propos') === 0;

  var T = fr ? {
    sending: 'Envoi en cours…',
    ok: 'Merci. Votre message a bien été envoyé.',
    okJob: 'Merci. Votre candidature a bien été envoyée.',
    fields: 'Veuillez remplir tous les champs obligatoires.',
    email: 'Veuillez entrer une adresse courriel valide.',
    captcha: 'La réponse au captcha est incorrecte.',
    choose: 'Veuillez faire un choix dans la liste.',
    fileType: 'Le fichier doit être au format PDF, DOC, DOCX, RTF, TXT ou ODT.',
    fileSize: 'Le fichier est trop volumineux (5 Mo maximum).',
    fail: 'Nous n’avons pas pu envoyer le formulaire. Veuillez réessayer plus tard ou nous appeler au 1-877-822-4400.',
    busy: 'Trop de demandes pour le moment. Veuillez réessayer plus tard.',
    wait: 'Veuillez patienter quelques secondes avant d’envoyer le formulaire.'
  } : {
    sending: 'Sending…',
    ok: 'Thank you. Your message has been sent.',
    okJob: 'Thank you. Your application has been sent.',
    fields: 'Please fill in all required fields.',
    email: 'Please enter a valid email address.',
    captcha: 'The captcha answer is not correct.',
    choose: 'Please choose an option from the list.',
    fileType: 'The file must be a PDF, DOC, DOCX, RTF, TXT or ODT.',
    fileSize: 'The file is too large (5 MB maximum).',
    fail: 'We could not send the form. Please try again later or call us at 1-877-822-4400.',
    busy: 'Too many requests right now. Please try again later.',
    wait: 'Please wait a few seconds before sending the form.'
  };

  var isCareers = !!form.querySelector('input[name="resume"]');
  var messageBox = document.getElementById('messageSection');
  var button = form.querySelector('button[type="submit"], input[type="submit"]');
  var opened = Date.now();
  var answer = 0;

  /* Hidden trap field for bots. */
  var trap = document.createElement('input');
  trap.type = 'text';
  trap.name = 'website';
  trap.tabIndex = -1;
  trap.autocomplete = 'off';
  trap.setAttribute('aria-hidden', 'true');
  trap.style.cssText = 'position:absolute;left:-5000px;width:1px;height:1px;opacity:0;';
  form.appendChild(trap);

  /* Simple question in place of the old picture captcha. */
  var question = form.querySelector('.captcha span');
  var reload = document.getElementById('reload');
  function newQuestion() {
    var a = 2 + Math.floor(Math.random() * 8), b = 2 + Math.floor(Math.random() * 8);
    answer = a + b;
    if (question) question.textContent = a + ' + ' + b + ' = ?';
    var input = form.querySelector('input[name="captcha"]');
    if (input) input.value = '';
  }
  newQuestion();
  if (reload) reload.addEventListener('click', newQuestion);

  function show(text, good) {
    if (!messageBox) { alert(text); return; }
    messageBox.innerHTML = '';
    var div = document.createElement('div');
    div.className = 'alert ' + (good ? 'alert-success' : 'alert-danger');
    div.setAttribute('role', 'alert');
    div.textContent = text;
    messageBox.appendChild(div);
    div.scrollIntoView({ behavior: 'smooth', block: 'center' });
  }

  function val(name) {
    var el = form.elements[name];
    return el ? String(el.value || '').trim() : '';
  }

  function readFile(file) {
    return new Promise(function (resolve, reject) {
      var r = new FileReader();
      r.onload = function () { resolve(String(r.result).split(',')[1] || ''); };
      r.onerror = reject;
      r.readAsDataURL(file);
    });
  }

  function endpoint() { return window.FORM_ENDPOINT || ''; }

  form.addEventListener('submit', function (ev) {
    ev.preventDefault();

    var payload = {
      type: isCareers ? 'careers' : 'contact',
      website: trap.value,
      opened: opened,
      language: fr ? 'fr' : 'en',
      page: path
    };

    var email = val('email');
    var select = form.querySelector('select');
    var selectOk = !select || (select.selectedIndex > 0 && select.value);

    if (isCareers) {
      payload.name = val('name'); payload.email = email;
      payload.position = val('position'); payload.cover_letter = val('cover_letter');
      if (!payload.name || !email || !payload.cover_letter) return show(T.fields, false);
    } else {
      payload.subject = val('subject'); payload.name = val('name'); payload.email = email;
      payload.phone = val('phone'); payload.company = val('company'); payload.message = val('message');
      if (!payload.name || !email || !payload.phone || !payload.company || !payload.message) return show(T.fields, false);
    }
    if (!selectOk) return show(T.choose, false);
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return show(T.email, false);
    if (parseInt(val('captcha'), 10) !== answer) { newQuestion(); return show(T.captcha, false); }
    if (Date.now() - opened < 3500) return show(T.wait, false);
    if (!endpoint()) return show(T.fail, false);

    var file = isCareers ? form.elements['resume'].files[0] : null;
    if (isCareers) {
      if (!file) return show(T.fields, false);
      if (!/\.(pdf|docx?|rtf|txt|odt)$/i.test(file.name)) return show(T.fileType, false);
      if (file.size > 5 * 1024 * 1024) return show(T.fileSize, false);
    }

    if (button) { button.disabled = true; button.setAttribute('data-label', button.textContent); button.textContent = T.sending; }
    show(T.sending, true);

    var ready = file ? readFile(file).then(function (b64) {
      payload.resume_name = file.name; payload.resume_type = file.type; payload.resume_data = b64;
    }) : Promise.resolve();

    ready.then(function () {
      return fetch(endpoint(), {
        method: 'POST',
        headers: { 'Content-Type': 'text/plain;charset=utf-8' },
        body: JSON.stringify(payload)
      });
    }).then(function (r) { return r.json(); }).then(function (res) {
      if (res && res.ok) {
        show(isCareers ? T.okJob : T.ok, true);
        form.reset(); newQuestion(); opened = Date.now();
      } else if (res && res.error === 'busy') {
        show(T.busy, false);
      } else if (res && res.error === 'file_type') {
        show(T.fileType, false);
      } else if (res && res.error === 'file_size') {
        show(T.fileSize, false);
      } else if (res && res.error === 'invalid') {
        show(T.fields, false);
      } else {
        show(T.fail, false);
      }
    }).catch(function () {
      show(T.fail, false);
    }).then(function () {
      if (button) { button.disabled = false; button.textContent = button.getAttribute('data-label') || button.textContent; }
    });
  });
})();

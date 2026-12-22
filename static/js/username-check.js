/*
 * Ajax #1 - live "is this username taken?" check.
 * Used on Sign up and on the Super Admin's "Add an admin account" form: any <form> with a
 * data-username-check="<url>" attribute. While the user types (after a short pause) we ask
 * the server and show the answer under the username box. The server checks the same rules
 * again when the form is submitted, so this is only a quick hint.
 */
(() => {
  'use strict';
  document.querySelectorAll('form[data-username-check]').forEach((form) => {
    const input = form.querySelector('input[name="username"]');
    if (!input) return;
    const url = form.dataset.usernameCheck;
    const note = document.createElement('small');
    note.className = 'username-status';
    note.setAttribute('aria-live', 'polite');
    input.insertAdjacentElement('afterend', note);

    let timer = null;
    let latest = 0; // ignore answers that arrive after a newer question was asked

    input.addEventListener('input', () => {
      clearTimeout(timer);
      const value = input.value.trim();
      note.textContent = '';
      note.className = 'username-status';
      if (!value) return;
      timer = setTimeout(async () => {
        const ask = ++latest;
        note.textContent = 'Checking…';
        const result = await Ajax.send(url + '?username=' + encodeURIComponent(value));
        if (ask !== latest) return;
        if (!result.ok) {
          note.textContent = result.data.message || 'Could not check the username right now.';
          note.className = 'username-status username-status--error';
          return;
        }
        note.textContent = result.data.message;
        note.className = 'username-status username-status--' + (result.data.available ? 'ok' : 'error');
      }, 400);
    });
  });
})();

/* login.js - checks the stored users, starts the session and goes to the role's home page. */
(() => {
  'use strict';
  if (!Auth.ready) return;

  const form = Utils.qs('#login-form');
  const message = Utils.qs('#form-message');
  const username = Utils.qs('#username');
  const password = Utils.qs('#password');

  Utils.enableInlineErrors(form);

  if (Utils.getParam('registered') === '1') {
    Utils.showMessage(message, 'Account created. Log in to continue.', 'success');
  }
  if (Utils.getParam('registered') === 'pending') {
    Utils.showMessage(message, 'Admin account requested. You can log in once the Super Admin approves it.', 'success');
  }

  form.addEventListener('submit', (event) => {
    event.preventDefault();
    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }
    const result = Auth.login(username.value, password.value);
    if (!result.ok) {
      Utils.showMessage(message, result.message, 'error');   // one generic message
      password.value = '';
      password.focus();
      return;
    }
    window.location.replace(Auth.homeUrlFor(result.user.role));
  });
})();

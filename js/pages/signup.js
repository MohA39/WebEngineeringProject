/* signup.js - sign-up form: HTML5 attributes do the basics, this file adds the rules HTML can't. */
(() => {
  'use strict';
  if (!Auth.ready) return;

  const form = Utils.qs('#signup-form');
  const field = {
    username: Utils.qs('#username'),
    email: Utils.qs('#email'),
    password: Utils.qs('#password'),
    confirm: Utils.qs('#confirm'),
    role: Utils.qs('#role')
  };
  const formMessage = Utils.qs('#form-message');

  Utils.enableInlineErrors(form);
  const errorBox = (name) => Utils.qs('[data-error-for="' + field[name].id + '"]', form);

  // Username and email must be unique among the stored users (ignoring case).
  function checkUsername() {
    const taken = field.username.value.trim() !== '' && Auth.isUsernameTaken(field.username.value);
    field.username.setCustomValidity(taken ? 'That username is already taken.' : '');
  }
  function checkEmail() {
    const taken = field.email.value.trim() !== '' && Auth.isEmailTaken(field.email.value);
    field.email.setCustomValidity(taken ? 'That email is already registered.' : '');
  }

  // Confirm password must equal password; runs again whenever either field changes.
  const MISMATCH = 'Passwords do not match.';
  function checkConfirm() {
    const mismatch = field.confirm.value !== '' && field.confirm.value !== field.password.value;
    field.confirm.setCustomValidity(mismatch ? MISMATCH : '');
    const box = errorBox('confirm');
    if (mismatch) box.textContent = MISMATCH;
    else if (box.textContent === MISMATCH) box.textContent = '';
  }

  field.username.addEventListener('input', checkUsername);
  field.email.addEventListener('input', checkEmail);
  field.password.addEventListener('input', checkConfirm);
  field.confirm.addEventListener('input', checkConfirm);

  form.addEventListener('submit', (event) => {
    event.preventDefault();
    Utils.hideMessage(formMessage);
    checkUsername();
    checkEmail();
    checkConfirm();
    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }

    const result = Auth.register({
      username: field.username.value,
      email: field.email.value,
      password: field.password.value,
      confirm: field.confirm.value,
      role: field.role.value
    });

    if (!result.ok) {
      Object.keys(result.errors).forEach((name) => {
        if (name === 'form') Utils.showMessage(formMessage, result.errors.form, 'error');
        else if (field[name]) errorBox(name).textContent = result.errors[name];
      });
      return;
    }
    const flag = result.user.status === 'Pending' ? 'pending' : '1';
    window.location.href = Utils.url('auth/login.html?registered=' + flag);
  });
})();

/*
 * Shared helper for our Ajax calls (plain fetch, no libraries).
 * Every request carries X-Requested-With so the server answers with JSON instead of a page.
 * Ajax.send() always resolves to { ok, status, data } - it never throws - so each caller only
 * has to show data.message when ok is false (network down, session ended, no permission...).
 */
const Ajax = (() => {
  'use strict';

  async function send(url, options = {}) {
    const headers = Object.assign({ 'X-Requested-With': 'XMLHttpRequest', 'Accept': 'application/json' },
      options.headers || {});
    let response;
    try {
      response = await fetch(url, Object.assign({}, options, { headers, credentials: 'same-origin' }));
    } catch (networkError) {
      return { ok: false, status: 0, data: { message: 'Could not reach the server. Check your connection and try again.' } };
    }
    let data = null;
    try {
      data = await response.json();
    } catch (notJson) {
      // e.g. Django's own 403 page when the CSRF token is missing or old.
      data = { message: 'Something went wrong (' + response.status + '). Reload the page and try again.' };
    }
    return { ok: response.ok && data.ok !== false, status: response.status, data };
  }

  /** Sends a <form> as a POST (its CSRF token included) and returns send()'s result. */
  function postForm(form) {
    return send(form.action, { method: 'POST', body: new FormData(form) });
  }

  /** Shows a message in a .form-message element; type is 'success' or 'error'. */
  function show(element, text, type) {
    element.textContent = text;
    element.className = 'form-message form-message--' + type;
    element.hidden = false;
  }

  return { send, postForm, show };
})();

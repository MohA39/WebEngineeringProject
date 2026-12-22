// functions used by username-check.js and review-queue.js

// sends the request and returns the JSON answer
// if something goes wrong it returns ok: false with a message to show
async function sendAjax(url, options = {}) {
  let response;
  try {
    response = await fetch(url, { ...options, headers: { 'X-Requested-With': 'XMLHttpRequest' } });
  } catch (error) {
    return { ok: false, message: 'Could not reach the server. Check your connection and try again.' };
  }
  try {
    return await response.json();
  } catch (error) {
    return { ok: false, message: 'Something went wrong (' + response.status + '). Reload the page and try again.' };
  }
}

function showMessage(element, text, type) {
  element.textContent = text;
  element.className = 'form-message form-message--' + type;
  element.hidden = false;
}
